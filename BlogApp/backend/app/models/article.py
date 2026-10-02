import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Enum,
    Table,
)
from sqlalchemy.orm import relationship
from app.database import Base


class ArticleStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"
    AI_DRAFT = "AI_DRAFT"


# Association table for Article and Tag
article_tags = Table(
    "article_tags",
    Base.metadata,
    Column("article_id", Integer, ForeignKey("articles.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(255), nullable=False, index=True)
    slug = Column(String(255), unique=True, nullable=False, index=True)
    excerpt = Column(Text, nullable=True)
    content_markdown = Column(Text, nullable=False)
    hero_image_url = Column(String(1024), nullable=True)
    hero_image_alt = Column(String(255), nullable=True)
    hero_image_prompt = Column(Text, nullable=True)
    
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)
    author_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    
    status = Column(
        Enum(ArticleStatus, values_callable=lambda obj: [e.value for e in obj]),
        default=ArticleStatus.DRAFT,
        nullable=False,
        index=True
    )
    
    published_at = Column(DateTime(timezone=True), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    
    reading_time_minutes = Column(Integer, default=1, nullable=False)
    seo_title = Column(String(255), nullable=True)
    seo_description = Column(String(500), nullable=True)
    canonical_url = Column(String(1024), nullable=True)

    # Relationships
    category = relationship("Category", back_populates="articles")
    author = relationship("User", back_populates="articles")
    tags = relationship("Tag", secondary=article_tags, back_populates="articles")
    sources = relationship("Source", back_populates="article", cascade="all, delete-orphan")


class Source(Base):
    __tablename__ = "sources"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    article_id = Column(Integer, ForeignKey("articles.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    publisher = Column(String(255), nullable=True)
    url = Column(String(1024), nullable=False)
    published_at = Column(DateTime(timezone=True), nullable=True)

    article = relationship("Article", back_populates="sources")
