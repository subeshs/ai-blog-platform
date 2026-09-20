import asyncio
import json
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, BackgroundTasks, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.feed_service import feed_service
from app.services.scoring_service import scoring_service
from app.services.synthesis_service import synthesis_service
from app.client.blog_client import blog_client

logger = logging.getLogger("blog_ai_service.agent_router")

router = APIRouter(prefix="/api", tags=["agent"])


class TopicResponse(BaseModel):
    id: int
    query_keyword: str
    title: str
    summary: str
    source: str
    source_url: str
    score: int
    category_suggestion: str
    discovered_at: str

    model_config = ConfigDict(from_attributes=True)


class DiscoverRequest(BaseModel):
    query: Optional[str] = Field(None, description="Keyword or topic to search, or None for trending")


class GenerateStreamRequest(BaseModel):
    topic_title: str = Field(..., min_length=3, max_length=255)
    reference_urls: List[str] = Field(default_factory=list)
    tone_preset: str = Field("DEEP_DIVE", description="DEEP_DIVE | EXECUTIVE | TUTORIAL")
    category_name: Optional[str] = None
    auto_save: bool = Field(False, description="If False, emits preview event without saving. If True, saves directly to BlogApp.")


class SaveDraftRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    excerpt: Optional[str] = None
    content_markdown: str = Field(..., min_length=10)
    category_id: Optional[int] = None
    sources: List[dict] = Field(default_factory=list)
    status: str = Field("AI_DRAFT")


async def _run_discovery_job(query: Optional[str], db: Session):
    """Background helper to execute feed aggregation and ranking."""
    try:
        raw_items = await feed_service.aggregate_all(query)
        existing_articles = await blog_client.get_existing_articles()
        scoring_service.rank_and_cache(raw_items, existing_articles, query, db)
    except Exception as exc:
        logger.error("Background discovery job failed: %s", exc)


@router.get("/topics", response_model=List[TopicResponse])
async def get_cached_topics(
    query: Optional[str] = Query(None, description="Keyword or topic filter"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db),
):
    """
    Sub-100ms endpoint returning cached topics from agent.db.
    If cache is missing or stale, triggers background discovery.
    """
    cached = scoring_service.get_cached_topics(query, db)
    if not cached:
        # Cache miss or expired: trigger immediate discovery or return fresh topics
        raw_items = await feed_service.aggregate_all(query)
        existing_articles = await blog_client.get_existing_articles()
        cached = scoring_service.rank_and_cache(raw_items, existing_articles, query, db)

    return [
        TopicResponse(
            id=t.id,
            query_keyword=t.query_keyword,
            title=t.title,
            summary=t.summary,
            source=t.source,
            source_url=t.source_url,
            score=t.score,
            category_suggestion=t.category_suggestion,
            discovered_at=t.discovered_at.isoformat() if t.discovered_at else "",
        )
        for t in cached
    ]


@router.post("/discover", response_model=List[TopicResponse])
async def discover_topics(
    payload: DiscoverRequest,
    db: Session = Depends(get_db),
):
    """
    Manual discovery trigger: queries live feeds, scores candidates,
    updates agent.db, and returns the top 10 topics.
    """
    raw_items = await feed_service.aggregate_all(payload.query)
    existing_articles = await blog_client.get_existing_articles()

    logger.info(
        "[/api/discover] raw_items (%d items):\n%s",
        len(raw_items),
        json.dumps(raw_items[:5], indent=2, default=str)
        + (f"\n... and {len(raw_items) - 5} more raw items" if len(raw_items) > 5 else ""),
    )
    logger.info(
        "[/api/discover] existing_articles (%d items):\n%s",
        len(existing_articles),
        json.dumps(existing_articles[:10], indent=2, default=str)
        + (f"\n... and {len(existing_articles) - 10} more existing articles" if len(existing_articles) > 10 else ""),
    )

    cached = scoring_service.rank_and_cache(raw_items, existing_articles, payload.query, db)

    return [
        TopicResponse(
            id=t.id,
            query_keyword=t.query_keyword,
            title=t.title,
            summary=t.summary,
            source=t.source,
            source_url=t.source_url,
            score=t.score,
            category_suggestion=t.category_suggestion,
            discovered_at=t.discovered_at.isoformat() if t.discovered_at else "",
        )
        for t in cached
    ]


@router.post("/generate-stream")
async def generate_article_stream(payload: GenerateStreamRequest):
    """
    Server-Sent Events (SSE) streaming endpoint that yields real-time progress events:
    - event: scraping
    - event: extracting
    - event: synthesizing
    - event: saving
    - event: completed (or error)
    """
    async def event_generator():
        queue = asyncio.Queue()

        async def callback(event_type: str, data: dict):
            await queue.put((event_type, data))

        async def worker():
            try:
                await synthesis_service.run_pipeline(
                    topic_title=payload.topic_title,
                    reference_urls=payload.reference_urls,
                    tone_preset=payload.tone_preset,
                    category_name=payload.category_name,
                    event_callback=callback,
                    auto_save=payload.auto_save,
                )
            except Exception as exc:
                logger.error("Synthesis pipeline error: %s", exc)
                await queue.put(("error", {"message": f"Synthesis failed: {str(exc)}"}))
            finally:
                await queue.put(None)  # Sentinel to close stream

        # Start pipeline worker in background
        task = asyncio.create_task(worker())

        while True:
            item = await queue.get()
            if item is None:
                break
            event_type, data = item
            yield f"event: {event_type}\ndata: {json.dumps(data)}\n\n"

        await task

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/save-draft")
async def save_draft_to_blogapp(payload: SaveDraftRequest):
    """
    Explicitly save a reviewed/edited AI draft to BlogApp as AI_DRAFT.
    """
    article_data = {
        "title": payload.title,
        "excerpt": payload.excerpt,
        "content_markdown": payload.content_markdown,
        "category_id": payload.category_id,
        "sources": payload.sources,
        "status": "AI_DRAFT",
    }
    try:
        created = await blog_client.create_article(article_data)
        return created
    except Exception as exc:
        logger.error("Failed to save draft to BlogApp: %s", exc)
        raise HTTPException(
            status_code=502,
            detail=f"Failed to save draft to BlogApp: {str(exc)}",
        )
