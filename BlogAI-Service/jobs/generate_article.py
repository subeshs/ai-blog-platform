import time
import argparse
from typing import Optional, List

from app.services.synthesis_service import synthesis_service
from app.services.notification_service import notification_service
from jobs.base import BaseJob, JobResult


class GenerateArticleJob(BaseJob):
    name = "generate_article"
    description = "Run full 2-tier synthesis and save AI_DRAFT article to BlogApp with Telegram alert."

    def setup_parser(self, parser: argparse.ArgumentParser):
        parser.add_argument(
            "--topic",
            "-t",
            type=str,
            required=True,
            help="Topic title to synthesize.",
        )
        parser.add_argument(
            "--urls",
            "-u",
            type=str,
            nargs="*",
            default=[],
            help="Reference URLs for ground-truth facts.",
        )
        parser.add_argument(
            "--tone",
            type=str,
            choices=["DEEP_DIVE", "EXECUTIVE", "TUTORIAL"],
            default="DEEP_DIVE",
            help="Editorial tone preset (default: DEEP_DIVE).",
        )
        parser.add_argument(
            "--category",
            type=str,
            default=None,
            help="Target category name in BlogApp.",
        )
        parser.add_argument(
            "--no-save",
            action="store_true",
            help="Do not save to BlogApp (preview only).",
        )
        parser.add_argument(
            "--no-notify",
            action="store_true",
            help="Disable Telegram alerts for this run.",
        )

    async def run(
        self,
        topic: str = "",
        urls: Optional[List[str]] = None,
        tone: str = "DEEP_DIVE",
        category: Optional[str] = None,
        no_save: bool = False,
        no_notify: bool = False,
        **kwargs,
    ) -> JobResult:
        if not topic:
            return JobResult(
                job_name=self.name,
                status="FAILED",
                error="Parameter 'topic' is required for generate_article job.",
            )

        start_time = time.time()
        reference_urls = urls or []
        auto_save = not no_save

        try:
            result = await synthesis_service.run_pipeline(
                topic_title=topic,
                reference_urls=reference_urls,
                tone_preset=tone,
                category_name=category,
                auto_save=auto_save,
            )

            # Send Telegram alert if auto_saved
            if auto_save and not no_notify:
                await notification_service.notify_article_drafted(result)

            duration = round(time.time() - start_time, 2)
            return JobResult(
                job_name=self.name,
                status="SUCCESS",
                duration_seconds=duration,
                data={
                    "article_id": result.get("id"),
                    "title": result.get("title"),
                    "slug": result.get("slug"),
                    "status": result.get("status", "AI_DRAFT"),
                },
            )

        except Exception as exc:
            duration = round(time.time() - start_time, 2)
            return JobResult(
                job_name=self.name,
                status="FAILED",
                duration_seconds=duration,
                error=str(exc),
            )


generate_article_job = GenerateArticleJob()

if __name__ == "__main__":
    GenerateArticleJob.cli()
