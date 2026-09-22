import sys
import time
import asyncio
import logging
import argparse
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger("blog_ai_service.jobs")


class JobResult(BaseModel):
    """Standard execution result returned by all jobs."""
    job_name: str
    status: str = Field("SUCCESS", description="SUCCESS | FAILED")
    duration_seconds: float = 0.0
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class BaseJob(ABC):
    """
    Abstract Base Class for modular jobs.
    Can be executed via CLI directly (python -m jobs.<job_name>)
    or scheduled periodically by the in-process scheduler.
    """
    name: str = "base_job"
    description: str = "Base Job Description"

    @abstractmethod
    async def run(self, **kwargs) -> JobResult:
        """Execute the job logic asynchronously."""
        pass

    def setup_parser(self, parser: argparse.ArgumentParser):
        """Override to add job-specific CLI arguments."""
        pass

    @classmethod
    def cli(cls, args_list: Optional[list] = None):
        """CLI entrypoint for running the job directly from the terminal."""
        instance = cls()
        parser = argparse.ArgumentParser(
            prog=f"python -m jobs.{instance.name}",
            description=instance.description,
        )
        instance.setup_parser(parser)
        args = parser.parse_args(args=args_list)
        kwargs = vars(args)

        # Configure basic stdout logging for CLI if not already configured
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] [%(name)s]: %(message)s",
        )

        start_time = time.time()
        print(f"\n[RUN] Running Job: {instance.name}...")
        try:
            result = asyncio.run(instance.run(**kwargs))
            duration = round(time.time() - start_time, 2)
            if result.status == "SUCCESS":
                print(f"[OK] Job '{instance.name}' completed in {duration}s.")
                if result.data:
                    print(f"[DATA] Result Data: {result.data}")
                sys.exit(0)
            else:
                print(f"[FAILED] Job '{instance.name}' failed: {result.error}")
                sys.exit(1)
        except Exception as exc:
            duration = round(time.time() - start_time, 2)
            print(f"[CRASH] Job '{instance.name}' crashed after {duration}s: {exc}")
            sys.exit(1)
