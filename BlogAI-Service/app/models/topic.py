from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime
from app.database import Base


class CachedTopic(Base):
    __tablename__ = "cached_topics"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    query_keyword = Column(String(100), default="trending", index=True, nullable=False)
    title = Column(String(255), nullable=False, index=True)
    summary = Column(Text, nullable=False)
    source = Column(String(100), nullable=False)
    source_url = Column(String(1024), nullable=False)
    score = Column(Integer, default=70, nullable=False)
    category_suggestion = Column(String(100), default="Technology", nullable=False)
    discovered_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    cached_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
