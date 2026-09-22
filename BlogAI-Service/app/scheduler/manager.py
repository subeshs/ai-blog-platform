import asyncio
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from app.database import SessionLocal
from app.models.scheduler import SchedulerConfig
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

    async def _execute_discovery(self):
        """Internal callback invoked by the scheduler engine."""
        logger.info("Scheduler triggering autonomous discovery job...")
        db = SessionLocal()
        try:
            config = self._get_or_create_config(db)
            config.last_status = "RUNNING"
            db.commit()

            # Run the discovery job across all configured keywords
            result = await discover_topics_job.run()

            # Refresh config after job run
            db.refresh(config)
            config.next_run_at = self.engine.get_next_run_time()
            db.commit()
            logger.info("Autonomous discovery completed with status: %s", result.status)
        except Exception as exc:
            logger.error("Autonomous discovery execution failed: %s", exc)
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
        asyncio.create_task(self._execute_discovery())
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
