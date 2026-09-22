import time
import argparse
from typing import Optional, List

from app.services.scraper_service import scraper_service
from app.providers.universal_provider import universal_provider
from jobs.base import BaseJob, JobResult


class ResearchTopicJob(BaseJob):
    name = "research_topic"
    description = "Scrape reference URLs and extract structured facts and metrics via Tier 1 LLM."

    def setup_parser(self, parser: argparse.ArgumentParser):
        parser.add_argument(
            "--topic",
            "-t",
            type=str,
            required=True,
            help="Topic title to research.",
        )
        parser.add_argument(
            "--urls",
            "-u",
            type=str,
            nargs="*",
            default=[],
            help="One or more reference URLs to scrape.",
        )

    async def run(
        self,
        topic: str = "",
        urls: Optional[List[str]] = None,
        **kwargs,
    ) -> JobResult:
        if not topic:
            return JobResult(
                job_name=self.name,
                status="FAILED",
                error="Parameter 'topic' is required for research_topic job.",
            )

        start_time = time.time()
        reference_urls = urls or []

        try:
            # 1. Scrape reference sources
            scraped_docs = await scraper_service.scrape_multiple(reference_urls)
            reference_texts = [doc["content"] for doc in scraped_docs if doc.get("content")]

            if not reference_texts:
                reference_texts = [f"Topic Overview: {topic}"]

            # 2. Extract facts via Tier 1 LLM
            extracted_facts = await universal_provider.extract_facts(reference_texts, topic)

            duration = round(time.time() - start_time, 2)
            return JobResult(
                job_name=self.name,
                status="SUCCESS",
                duration_seconds=duration,
                data={
                    "topic": topic,
                    "urls_scraped": len(scraped_docs),
                    "extracted_facts": extracted_facts,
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


research_topic_job = ResearchTopicJob()

if __name__ == "__main__":
    ResearchTopicJob.cli()
