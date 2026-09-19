from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class SourceBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    publisher: Optional[str] = Field(None, max_length=255)
    url: str = Field(..., max_length=1024)
    published_at: Optional[datetime] = None


class SourceCreate(SourceBase):
    pass


class SourceUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    publisher: Optional[str] = Field(None, max_length=255)
    url: Optional[str] = Field(None, max_length=1024)
    published_at: Optional[datetime] = None


class SourceResponse(SourceBase):
    id: int
    article_id: int

    model_config = ConfigDict(from_attributes=True)
