import asyncio
import json
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, BackgroundTasks, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.services.feed_service import feed_service
from app.services.scoring_service import scoring_service
from app.services.synthesis_service import synthesis_service
from app.client.blog_client import blog_client
from app.auth import get_current_auth

logger = logging.getLogger("blog_ai_service.agent_router")

router = APIRouter(
    prefix="/api",
    tags=["agent"],
    dependencies=[Depends(get_current_auth)],
)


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
        # Dispatch Telegram review notification
        try:
            from app.services.notification_service import notification_service
            await notification_service.notify_article_drafted(created)
        except Exception as n_err:
            logger.warning("Could not dispatch Telegram review notification: %s", n_err)
        return created
    except Exception as exc:
        logger.error("Failed to save draft to BlogApp: %s", exc)
        raise HTTPException(
            status_code=502,
            detail=f"Failed to save draft to BlogApp: {str(exc)}",
        )


class TelegramConfigRequest(BaseModel):
    bot_token: Optional[str] = None
    chat_id: Optional[str] = None


@router.get("/telegram/status")
async def get_telegram_bot_status():
    """Check Telegram bot status, configuration, and connectivity."""
    from app.services.telegram_bot_service import telegram_bot_service

    token = telegram_bot_service.bot_token
    chat_id = telegram_bot_service.chat_id
    masked_token = f"{token[:6]}...{token[-4:]}" if len(token) > 10 else ("configured" if token else "not_set")

    return {
        "is_configured": bool(token and chat_id),
        "token_set": bool(token),
        "masked_token": masked_token,
        "is_bot_enabled": settings.TELEGRAM_BOT_ENABLED,
        "is_polling_active": telegram_bot_service._running,
        "chat_id_set": bool(chat_id),
        "chat_id": chat_id if chat_id else None,
        "frontend_url": settings.FRONTEND_URL,
    }


@router.post("/telegram/config")
async def update_telegram_config(payload: TelegramConfigRequest):
    """Dynamically update Telegram token or Chat ID in memory and .env file."""
    import os
    env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))

    lines = []
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

    token_written = False
    chat_id_written = False
    new_lines = []

    for line in lines:
        if payload.bot_token is not None and line.strip().startswith("TELEGRAM_BOT_TOKEN="):
            new_lines.append(f"TELEGRAM_BOT_TOKEN={payload.bot_token.strip()}\n")
            token_written = True
        elif payload.chat_id is not None and line.strip().startswith("TELEGRAM_CHAT_ID="):
            new_lines.append(f"TELEGRAM_CHAT_ID={payload.chat_id.strip()}\n")
            chat_id_written = True
        else:
            new_lines.append(line)

    if payload.bot_token is not None and not token_written:
        new_lines.append(f"TELEGRAM_BOT_TOKEN={payload.bot_token.strip()}\n")
    if payload.chat_id is not None and not chat_id_written:
        new_lines.append(f"TELEGRAM_CHAT_ID={payload.chat_id.strip()}\n")

    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

    # Reload in settings
    settings.reload_env()

    from app.services.telegram_bot_service import telegram_bot_service
    if not telegram_bot_service._running:
        await telegram_bot_service.start()

    return {
        "status": "success",
        "bot_token_set": bool(payload.bot_token or settings.TELEGRAM_BOT_TOKEN),
        "chat_id_set": bool(payload.chat_id or settings.TELEGRAM_CHAT_ID),
        "is_polling_active": telegram_bot_service._running,
    }


@router.post("/telegram/review/{article_id}")
async def send_article_to_telegram_for_review(article_id: int):
    """
    Manually dispatch a Telegram Editorial Review card for an article by ID.
    Useful for re-reviewing or sending an existing draft to Telegram.
    """
    article = await blog_client.get_article(article_id)
    if not article:
        raise HTTPException(status_code=404, detail=f"Article #{article_id} not found in BlogApp")

    from app.services.notification_service import notification_service
    sent = await notification_service.notify_article_drafted(article)
    return {
        "status": "dispatched" if sent else "skipped_or_not_configured",
        "article_id": article_id,
        "title": article.get("title"),
        "telegram_configured": notification_service.is_telegram_configured,
    }

