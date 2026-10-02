import asyncio
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from app.database import SessionLocal
from app.models.scheduler import SchedulerConfig, JobExecutionLog
from app.scheduler.engine import scheduler_engine
from jobs.discover_topics import discover_topics_job

logger = logging.getLogger("blog_ai_service.scheduler.manager")


class SchedulerManager:
    """
    Manages the lifecycle of scheduled jobs, bridging SQLite agent.db
    configuration with the in-process SchedulerEngine.
    """

    def __init__(self):
        self.engine = scheduler_engine

    def _get_or_create_config(self, db) -> SchedulerConfig:
        """Fetch or initialize the singleton SchedulerConfig row."""
        config = db.query(SchedulerConfig).filter(SchedulerConfig.id == 1).first()
        if not config:
            config = SchedulerConfig(
                id=1,
                is_enabled=False,
                interval_minutes=360,
                keywords='["trending", "Artificial Intelligence", "Clean Energy", "Quantum Computing"]',
                last_status="IDLE",
            )
            db.add(config)
            db.commit()
            db.refresh(config)
        return config

    async def _execute_discovery(self, trigger_type: str = "SCHEDULED"):
        """Internal callback invoked by the scheduler engine or on-demand trigger."""
        logger.info("Scheduler triggering autonomous discovery job (trigger=%s)...", trigger_type)
        db = SessionLocal()
        start_time = datetime.now(timezone.utc)
        log_entry = JobExecutionLog(
            job_name="discover_topics",
            trigger_type=trigger_type,
            started_at=start_time,
            status="RUNNING",
        )
        db.add(log_entry)
        db.commit()
        db.refresh(log_entry)

        try:
            config = self._get_or_create_config(db)
            config.last_status = "RUNNING"
            db.commit()

            # Run the discovery job across all configured keywords
            result = await discover_topics_job.run()

            # Refresh and update log entry
            now = datetime.now(timezone.utc)
            duration = int((now - start_time).total_seconds())
            topics_count = result.data.get("total_topics_cached", 0) if result.data else 0

            log_entry.completed_at = now
            log_entry.duration_seconds = duration
            log_entry.status = result.status
            log_entry.topics_count = topics_count
            log_entry.error_message = result.error
            db.commit()

            # Refresh config after job run
            db.refresh(config)
            config.next_run_at = self.engine.get_next_run_time()
            db.commit()
            logger.info("Autonomous discovery completed with status: %s (duration: %ds)", result.status, duration)
        except Exception as exc:
            logger.error("Autonomous discovery execution failed: %s", exc)
            now = datetime.now(timezone.utc)
            duration = int((now - start_time).total_seconds())
            log_entry.completed_at = now
            log_entry.duration_seconds = duration
            log_entry.status = "FAILED"
            log_entry.error_message = str(exc)
            try:
                config = self._get_or_create_config(db)
                config.last_status = "FAILED"
                config.last_error = str(exc)
                db.commit()
            except Exception:
                pass
        finally:
            db.close()

    def initialize(self):
        """
        Initialize the scheduler on server startup.
        Loads configuration from agent.db and configures the engine.
        """
        db = SessionLocal()
        try:
            config = self._get_or_create_config(db)
            self.engine.start()

            # Schedule the discovery callback
            self.engine.schedule_discovery(
                job_func=self._execute_discovery,
                interval_minutes=config.interval_minutes,
            )

            if config.is_enabled:
                logger.info("Autonomous Scheduler is ENABLED (Interval: %dm).", config.interval_minutes)
                config.next_run_at = self.engine.get_next_run_time()
                db.commit()
            else:
                logger.info("Autonomous Scheduler is currently DISABLED. Pausing engine.")
                self.engine.pause()
                config.next_run_at = None
                db.commit()

        except Exception as exc:
            logger.error("Failed to initialize scheduler: %s", exc)
        finally:
            db.close()

    def shutdown(self):
        """Clean shutdown of scheduler engine."""
        self.engine.shutdown()

    def toggle(self, is_enabled: bool, db: Optional[Any] = None) -> Dict[str, Any]:
        """Turn the scheduler ON or OFF dynamically."""
        close_db = False
        if db is None:
            db = SessionLocal()
            close_db = True
        try:
            config = self._get_or_create_config(db)
            config.is_enabled = is_enabled

            if is_enabled:
                self.engine.resume()
                config.next_run_at = self.engine.get_next_run_time()
                logger.info("Scheduler enabled. Next run at: %s", config.next_run_at)
            else:
                self.engine.pause()
                config.next_run_at = None
                logger.info("Scheduler paused.")

            db.commit()
            db.refresh(config)
            return self._format_status(config)
        finally:
            if close_db:
                db.close()

    def update_config(
        self,
        interval_minutes: Optional[int] = None,
        keywords: Optional[List[str]] = None,
        db: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """Update interval frequency and/or tracked keywords."""
        close_db = False
        if db is None:
            db = SessionLocal()
            close_db = True
        try:
            config = self._get_or_create_config(db)

            if interval_minutes is not None and interval_minutes >= 5:
                config.interval_minutes = interval_minutes
                self.engine.schedule_discovery(
                    job_func=self._execute_discovery,
                    interval_minutes=interval_minutes,
                )
                if not config.is_enabled:
                    self.engine.pause()

            if keywords is not None:
                config.set_keywords_list(keywords)

            if config.is_enabled:
                config.next_run_at = self.engine.get_next_run_time()
            else:
                config.next_run_at = None

            db.commit()
            db.refresh(config)
            return self._format_status(config)
        finally:
            if close_db:
                db.close()

    def trigger_now(self) -> Dict[str, Any]:
        """Trigger an immediate out-of-band discovery run."""
        asyncio.create_task(self._execute_discovery(trigger_type="MANUAL"))
        return {"status": "TRIGGERED", "message": "Autonomous discovery job started in background."}

    def get_status(self, db: Optional[Any] = None) -> Dict[str, Any]:
        """Get current scheduler status and next run time."""
        close_db = False
        if db is None:
            db = SessionLocal()
            close_db = True
        try:
            config = self._get_or_create_config(db)
            return self._format_status(config)
        finally:
            if close_db:
                db.close()

    def get_history(self, limit: int = 20, db: Optional[Any] = None) -> List[Dict[str, Any]]:
        """Retrieve recent scheduler execution logs."""
        close_db = False
        if db is None:
            db = SessionLocal()
            close_db = True
        try:
            logs = (
                db.query(JobExecutionLog)
                .order_by(JobExecutionLog.started_at.desc())
                .limit(limit)
                .all()
            )
            return [l.to_dict() for l in logs]
        finally:
            if close_db:
                db.close()

    def get_notifications(self, limit: int = 10, db: Optional[Any] = None) -> List[Dict[str, Any]]:
        """Retrieve recent in-app notifications generated by scheduler runs."""
        history = self.get_history(limit=limit, db=db)
        notifications = []
        for h in history:
            if h["status"] == "SUCCESS":
                count = h.get("topics_count", 0)
                msg = f"Autonomous discovery completed: {count} topic{'s' if count != 1 else ''} cached and ranked."
                notifications.append({
                    "id": f"exec-{h['id']}",
                    "title": "Topic Discovery Completed",
                    "message": msg,
                    "type": "success",
                    "timestamp": h["completed_at"] or h["started_at"],
                    "link": "/admin/ai",
                })
            elif h["status"] == "FAILED":
                notifications.append({
                    "id": f"exec-{h['id']}",
                    "title": "Discovery Run Failed",
                    "message": h.get("error_message") or "An error occurred during feed ingestion.",
                    "type": "error",
                    "timestamp": h["completed_at"] or h["started_at"],
                    "link": "/admin/ai",
                })
        return notifications


    def _format_status(self, config: SchedulerConfig) -> Dict[str, Any]:
        next_run = self.engine.get_next_run_time() if config.is_enabled else None
        return {
            "is_enabled": config.is_enabled,
            "interval_minutes": config.interval_minutes,
            "keywords": config.get_keywords_list(),
            "last_run_at": config.last_run_at.isoformat() if config.last_run_at else None,
            "next_run_at": next_run.isoformat() if next_run else None,
            "last_status": config.last_status,
            "last_error": config.last_error,
        }


scheduler_manager = SchedulerManager()
