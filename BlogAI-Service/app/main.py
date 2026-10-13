import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.routers.agent import router as agent_router
from app.routers.scheduler import router as scheduler_router
from app.routers.image import router as image_router
from app.scheduler.manager import scheduler_manager
from app.services.feed_service import feed_service
from app.services.telegram_bot_service import telegram_bot_service
from app.logger import setup_logging

setup_logging()
logger = logging.getLogger("blog_ai_service.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Validate critical security configuration (e.g. no default secrets in production)
    settings.validate_security()
    logger.info("Initializing BlogAI-Service database...")
    init_db()
    logger.info("Initializing in-process autonomous scheduler...")
    scheduler_manager.initialize()
    logger.info("Starting Telegram editorial review bot...")
    await telegram_bot_service.start()
    logger.info("BlogAI-Service initialized on port %d", settings.PORT)
    yield
    logger.info("Stopping Telegram editorial review bot...")
    await telegram_bot_service.stop()
    logger.info("Shutting down in-process autonomous scheduler...")
    scheduler_manager.shutdown()
    logger.info("Closing feed service persistent connections...")
    await feed_service.close()
    logger.info("BlogAI-Service shutting down.")


app = FastAPI(
    title="BlogAI-Service",
    description="Decoupled AI microservice for multi-source ingestion and publication synthesis",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware to allow BlogApp frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

import os
from fastapi.staticfiles import StaticFiles

uploads_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "uploads"))
os.makedirs(os.path.join(uploads_dir, "hero_images"), exist_ok=True)
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")

app.include_router(agent_router)
app.include_router(scheduler_router)
app.include_router(image_router)

from typing import Optional
from fastapi import WebSocket, WebSocketDisconnect, Query, status
from app.services.websocket_manager import websocket_manager
from app.auth import verify_ws_token


@app.websocket("/ws/notifications")
async def websocket_notifications_endpoint(
    websocket: WebSocket,
    token: Optional[str] = Query(None),
):
    """In-process real-time notification stream for authenticated BlogApp admin interfaces."""
    claims = verify_ws_token(token)
    if not claims:
        logger.warning("Rejected unauthenticated WebSocket connection attempt on /ws/notifications")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket_manager.connect(websocket)
    try:
        await websocket.send_text('{"type": "connected", "message": "Notification stream active"}')
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text('{"type": "pong"}')
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket)
    except Exception as exc:
        logger.debug("WebSocket client closed: %s", exc)
        websocket_manager.disconnect(websocket)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "BlogAI-Service",
        "port": settings.PORT,
        "ai_base_url": settings.AI_BASE_URL,
        "tier1_model": settings.TIER1_MODEL,
        "tier2_model": settings.TIER2_MODEL,
        "simulation_mode": not bool(settings.AI_API_KEY),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
