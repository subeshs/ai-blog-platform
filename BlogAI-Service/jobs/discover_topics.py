import time
import asyncio
import logging
import argparse
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any

from app.database import SessionLocal
from app.models.scheduler import SchedulerConfig
from app.services.feed_service import feed_service
from app.services.scoring_service import scoring_service
from app.services.notification_service import notification_service
from app.client.blog_client import blog_client
from jobs.base import BaseJob, JobResult

logger = logging.getLogger("blog_ai_service.jobs.discover_topics")


class DiscoverTopicsJob(BaseJob):
    name = "discover_topics"
    description = "Ingest live feeds across keywords, score candidates (0-100), update cache, and alert Telegram."

    def setup_parser(self, parser: argparse.ArgumentParser):
        parser.add_argument(
            "--query",
            "-q",
            type=str,
            default=None,
            help="Specific keyword to discover. If omitted, uses keywords stored in database.",
        )
        parser.add_argument(
            "--limit",
            "-l",
            type=int,
            default=10,
            help="Maximum topics to cache per keyword (default: 10).",
        )
        parser.add_argument(
            "--no-notify",
            action="store_true",
            help="Disable Telegram alerts for this run.",
        )

    async def run(
        self,
        query: Optional[str] = None,
        limit: int = 10,
        no_notify: bool = False,
        db: Optional[Any] = None,
        **kwargs,
    ) -> JobResult:
        start_time = time.time()
        close_db = False
        if db is None:
            db = SessionLocal()
            close_db = True

        try:
            # 1. Determine target keywords
            keywords: List[str] = []
            if query and query.strip():
                keywords = [query.strip()]
            else:
                config = db.query(SchedulerConfig).filter(SchedulerConfig.id == 1).first()
                if config:
                    keywords = config.get_keywords_list()
                if not keywords:
                    keywords = ["trending"]

            # 2. Fetch existing articles once for deduplication
            existing_articles = await blog_client.get_existing_articles()

            total_discovered = 0
            all_cached_topics = []

            # 3. Fetch feeds for all keywords concurrently with bounded concurrency
            semaphore = asyncio.Semaphore(3)

            async def _fetch_for_keyword(k: str):
                async with semaphore:
                    items = await feed_service.aggregate_all(k)
                    return k, items

            fetch_tasks = [_fetch_for_keyword(k) for k in keywords]
            fetch_results = await asyncio.gather(*fetch_tasks, return_exceptions=True)

            # Persist and score results sequentially to ensure DB consistency
            for res_item in fetch_results:
                if isinstance(res_item, Exception):
                    logger.warning("Feed fetch error for keyword: %s", res_item)
                    continue
                kw, raw_items = res_item
                cached = scoring_service.rank_and_cache(
                    raw_items=raw_items,
                    existing_articles=existing_articles,
                    query=kw,
                    db=db,
                    limit=limit,
                )
                total_discovered += len(cached)
                all_cached_topics.extend(cached)

                # Send Telegram notification if enabled
                if not no_notify:
                    topics_data = [
                        {
                            "id": t.id,
                            "title": t.title,
                            "score": t.score,
                            "source": t.source,
                            "source_url": t.source_url,
                            "category_suggestion": t.category_suggestion,
                        }
                        for t in cached
                    ]
                    await notification_service.notify_topics_discovered(kw, topics_data)

            # 4. Update SchedulerConfig tracking in agent.db
            config = db.query(SchedulerConfig).filter(SchedulerConfig.id == 1).first()
            now = datetime.now(timezone.utc)
            if config:
                config.last_run_at = now
                config.last_status = "SUCCESS"
                config.last_error = None
                if config.interval_minutes:
                    config.next_run_at = now + timedelta(minutes=config.interval_minutes)
                db.commit()

            duration = round(time.time() - start_time, 2)
            lean_topics = [
                {
                    "id": t.id,
                    "title": t.title,
                    "score": t.score,
                    "source": t.source,
                    "url": t.source_url,
                    "category": t.category_suggestion,
                }
                for t in all_cached_topics
            ]
            return JobResult(
                job_name=self.name,
                status="SUCCESS",
                duration_seconds=duration,
                data={
                    "keywords_processed": keywords,
                    "total_topics_cached": total_discovered,
                    "timestamp": now.isoformat(),
                    "input": {
                        "keywords": keywords,
                        "limit": limit,
                    },
                    "output": {
                        "total_discovered": total_discovered,
                        "topics": lean_topics,
                    },
                },
            )

        except Exception as exc:
            duration = round(time.time() - start_time, 2)
            # Record failure in database
            try:
                config = db.query(SchedulerConfig).filter(SchedulerConfig.id == 1).first()
                if config:
                    config.last_run_at = datetime.now(timezone.utc)
                    config.last_status = "FAILED"
                    config.last_error = str(exc)
                    db.commit()
            except Exception:
                pass

            return JobResult(
                job_name=self.name,
                status="FAILED",
                duration_seconds=duration,
                error=str(exc),
            )
        finally:
            if close_db:
                db.close()


discover_topics_job = DiscoverTopicsJob()

if __name__ == "__main__":
    DiscoverTopicsJob.cli()
