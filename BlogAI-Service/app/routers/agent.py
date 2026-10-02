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
    query: Optional[str] = Field(None, description="Keyword or comma-separated keywords, or None for trending")
    keywords: Optional[List[str]] = Field(None, description="List of keywords to discover")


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
    hero_image_url: Optional[str] = None
    hero_image_prompt: Optional[str] = None
    seo_title: Optional[str] = None
    seo_description: Optional[str] = None
    tag_names: Optional[List[str]] = Field(default_factory=list)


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
    query: Optional[str] = Query(None, description="Keyword or comma-separated keywords"),
    keywords: Optional[List[str]] = Query(None, description="List of keywords to filter by"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db),
):
    """
    Sub-100ms endpoint returning cached topics from agent.db.
    If cache is missing or stale, triggers background discovery.
    """
    keyword_list: List[str] = []
    if keywords:
        keyword_list.extend([k.strip() for k in keywords if k and k.strip()])
    if query:
        parts = [p.strip() for p in query.split(",") if p and p.strip()]
        keyword_list.extend(parts)

    target_query = keyword_list if keyword_list else None
    cached = scoring_service.get_cached_topics(target_query, db)
    if not cached:
        # Cache miss or expired: trigger immediate discovery or return fresh topics
        raw_items = []
        feed_kws = target_query if target_query else [None]
        for kw in feed_kws:
            items = await feed_service.aggregate_all(kw)
            raw_items.extend(items)
        existing_articles = await blog_client.get_existing_articles()
        primary_kw = target_query[0] if target_query else None
        cached = scoring_service.rank_and_cache(raw_items, existing_articles, primary_kw, db)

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
    target_kws: List[Optional[str]] = []
    if payload.keywords:
        target_kws.extend([k.strip() for k in payload.keywords if k and k.strip()])
    elif payload.query:
        parts = [p.strip() for p in payload.query.split(",") if p and p.strip()]
        target_kws.extend(parts)
    else:
        target_kws = [None]

    existing_articles = await blog_client.get_existing_articles()
    all_cached = []

    # Fetch feeds concurrently across keywords
    semaphore = asyncio.Semaphore(3)

    async def _fetch_kw(k: Optional[str]):
        async with semaphore:
            items = await feed_service.aggregate_all(k)
            return k, items

    kw_tasks = [_fetch_kw(k) for k in target_kws]
    kw_results = await asyncio.gather(*kw_tasks, return_exceptions=True)

    for item in kw_results:
        if isinstance(item, Exception):
            logger.warning("Error fetching feeds: %s", item)
            continue
        kw, raw_items = item
        cached = scoring_service.rank_and_cache(raw_items, existing_articles, kw, db)
        all_cached.extend(cached)

    all_cached.sort(key=lambda x: x.score, reverse=True)
    top_cached = all_cached[:10]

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
        for t in top_cached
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
        "hero_image_url": payload.hero_image_url,
        "hero_image_prompt": payload.hero_image_prompt,
        "seo_title": payload.seo_title,
        "seo_description": payload.seo_description,
        "tag_names": payload.tag_names,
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
