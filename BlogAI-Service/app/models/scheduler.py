import json
from datetime import datetime, timezone
from typing import List
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


DEFAULT_KEYWORDS = [
    "trending",
    "Artificial Intelligence",
    "Clean Energy",
    "Quantum Computing",
]
DEFAULT_KEYWORDS_JSON = json.dumps(DEFAULT_KEYWORDS)


class SchedulerConfig(Base):
    """
    Singleton configuration row (id=1) storing autonomous discovery schedule,
    target keywords, and last execution status in agent.db.
    """
    __tablename__ = "scheduler_config"

    id = Column(Integer, primary_key=True, default=1)
    is_enabled = Column(Boolean, default=False, nullable=False)
    interval_minutes = Column(Integer, default=360, nullable=False)  # 6 hours default
    keywords: Mapped[str] = mapped_column(
        Text,
        default=DEFAULT_KEYWORDS_JSON,
        nullable=False,
    )
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    next_run_at = Column(DateTime(timezone=True), nullable=True)
    last_status = Column(String(50), default="IDLE", nullable=False)  # IDLE, RUNNING, SUCCESS, FAILED
    last_error = Column(Text, nullable=True)

    def __init__(self, **kwargs):
        if "keywords" not in kwargs or kwargs["keywords"] is None:
            kwargs["keywords"] = DEFAULT_KEYWORDS_JSON
        super().__init__(**kwargs)

    def get_keywords_list(self) -> List[str]:
        """Deserialize JSON keywords string to list safely."""
        if not self.keywords:
            return DEFAULT_KEYWORDS.copy()
        if isinstance(self.keywords, list):
            return self.keywords
        try:
            parsed = json.loads(str(self.keywords))
            if isinstance(parsed, list):
                return parsed
            return DEFAULT_KEYWORDS.copy()
        except (json.JSONDecodeError, TypeError, ValueError):
            return DEFAULT_KEYWORDS.copy()

    def set_keywords_list(self, keywords_list: List[str]):
        """Serialize list to JSON keywords string."""
        if not isinstance(keywords_list, list):
            keywords_list = DEFAULT_KEYWORDS.copy()
        self.keywords = json.dumps(keywords_list)


class JobExecutionLog(Base):
    """
    Audit log persisting every execution of autonomous discovery or background jobs.
    Allows editors to inspect history, duration, topics discovered, and errors.
    """
    __tablename__ = "job_execution_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_name = Column(String(100), default="discover_topics", nullable=False)
    trigger_type = Column(String(50), default="SCHEDULED", nullable=False)  # SCHEDULED, MANUAL, CLI
    started_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_seconds = Column(Integer, default=0, nullable=False)
    status = Column(String(50), default="RUNNING", nullable=False)  # RUNNING, SUCCESS, FAILED
    topics_count = Column(Integer, default=0, nullable=False)
    error_message = Column(Text, nullable=True)
    details = Column(Text, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "job_name": self.job_name,
            "trigger_type": self.trigger_type,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_seconds": self.duration_seconds,
            "status": self.status,
            "topics_count": self.topics_count,
            "error_message": self.error_message,
        }

