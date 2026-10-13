import logging
from datetime import datetime, timezone
from typing import Optional, Callable
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger("blog_ai_service.scheduler.engine")


class SchedulerEngine:
    """
    In-process asynchronous timer engine wrapping APScheduler AsyncIOScheduler.
    Runs non-blocking inside the FastAPI event loop with $0 extra hosting cost.
    """

    JOB_ID = "autonomous_topic_discovery"

    def __init__(self):
        self._scheduler = AsyncIOScheduler()
        self._is_running = False

    @property
    def is_running(self) -> bool:
        return self._is_running and self._scheduler.running

    def start(self):
        """Start the background scheduler."""
        if not self._scheduler.running:
            self._scheduler.start()
            self._is_running = True
            logger.info("SchedulerEngine started successfully.")

    def shutdown(self):
        """Shutdown the scheduler cleanly."""
        if self._scheduler.running:
            self._scheduler.shutdown(wait=False)
            self._is_running = False
            logger.info("SchedulerEngine shut down.")

    def schedule_discovery(
        self,
        job_func: Callable,
        interval_minutes: int,
        start_date: Optional[datetime] = None,
    ):
        """Register or update the recurring discovery job with optional start_date."""
        trigger_kwargs = {"minutes": max(5, interval_minutes)}
        if start_date:
            trigger_kwargs["start_date"] = start_date

        trigger = IntervalTrigger(**trigger_kwargs)
        self._scheduler.add_job(
            job_func,
            trigger=trigger,
            id=self.JOB_ID,
            name="Autonomous Topic Discovery",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        logger.info(
            "Scheduled discovery job every %d minutes (next run: %s)",
            interval_minutes,
            self.get_next_run_time(),
        )

    def pause(self):
        """Pause the scheduled job (ON -> OFF)."""
        job = self._scheduler.get_job(self.JOB_ID)
        if job:
            job.pause()
            logger.info("Paused scheduled discovery job.")

    def resume(self):
        """Resume the scheduled job (OFF -> ON)."""
        job = self._scheduler.get_job(self.JOB_ID)
        if job:
            job.resume()
            logger.info("Resumed scheduled discovery job.")

    def remove_job(self):
        """Remove the scheduled discovery job."""
        if self._scheduler.get_job(self.JOB_ID):
            self._scheduler.remove_job(self.JOB_ID)
            logger.info("Removed discovery job from scheduler.")

    def get_next_run_time(self) -> Optional[datetime]:
        """Get the next scheduled execution datetime."""
        job = self._scheduler.get_job(self.JOB_ID)
        if job and job.next_run_time:
            return job.next_run_time.astimezone(timezone.utc)
        return None


scheduler_engine = SchedulerEngine()
