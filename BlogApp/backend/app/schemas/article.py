from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from app.models.article import ArticleStatus
from app.schemas.category import CategoryResponse
from app.schemas.tag import TagResponse
from app.schemas.source import SourceCreate, SourceResponse


class UserSimple(BaseModel):
    id: int
    email: str
    role: str

    model_config = ConfigDict(from_attributes=True)


class ArticleBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    slug: Optional[str] = Field(None, max_length=255)
    excerpt: Optional[str] = None
    content_markdown: str = Field(..., min_length=1)
    hero_image_url: Optional[str] = Field(None, max_length=1024)
    hero_image_alt: Optional[str] = Field(None, max_length=255)
    hero_image_prompt: Optional[str] = None
    category_id: Optional[int] = None
    seo_title: Optional[str] = Field(None, max_length=255)
    seo_description: Optional[str] = Field(None, max_length=500)
    canonical_url: Optional[str] = Field(None, max_length=1024)


class ArticleCreate(ArticleBase):
    status: ArticleStatus = ArticleStatus.DRAFT
    tag_ids: Optional[List[int]] = []
    tag_names: Optional[List[str]] = []
    sources: Optional[List[SourceCreate]] = []


class ArticleUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    slug: Optional[str] = Field(None, max_length=255)
    excerpt: Optional[str] = None
    content_markdown: Optional[str] = Field(None, min_length=1)
    hero_image_url: Optional[str] = Field(None, max_length=1024)
    hero_image_alt: Optional[str] = Field(None, max_length=255)
    hero_image_prompt: Optional[str] = None
    category_id: Optional[int] = None
    status: Optional[ArticleStatus] = None
    tag_ids: Optional[List[int]] = None
    tag_names: Optional[List[str]] = None
    sources: Optional[List[SourceCreate]] = None
    seo_title: Optional[str] = Field(None, max_length=255)
    seo_description: Optional[str] = Field(None, max_length=500)
    canonical_url: Optional[str] = Field(None, max_length=1024)


class ArticleListResponse(BaseModel):
    id: int
    title: str
    slug: str
    excerpt: Optional[str] = None
    hero_image_url: Optional[str] = None
    hero_image_alt: Optional[str] = None
    hero_image_prompt: Optional[str] = None
    category: Optional[CategoryResponse] = None
    tags: List[TagResponse] = []
    author: Optional[UserSimple] = None
    status: ArticleStatus
    published_at: Optional[datetime] = None
    created_at: datetime
    reading_time_minutes: int

    model_config = ConfigDict(from_attributes=True)


class ArticleDetailResponse(ArticleListResponse):
    content_markdown: str
    sources: List[SourceResponse] = []
    seo_title: Optional[str] = None
    seo_description: Optional[str] = None
    canonical_url: Optional[str] = None
    updated_at: datetime
    related_articles: Optional[List[ArticleListResponse]] = []

    model_config = ConfigDict(from_attributes=True)


class ArchiveMonthGroup(BaseModel):
    month_name: str
    month_number: int
    count: int
    articles: List[ArticleListResponse]


class ArchiveYearGroup(BaseModel):
    year: int
    count: int
    months: List[ArchiveMonthGroup]
