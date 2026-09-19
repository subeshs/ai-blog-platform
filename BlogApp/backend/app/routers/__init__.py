from app.routers.articles import router as articles_router
from app.routers.categories import router as categories_router
from app.routers.tags import router as tags_router
from app.routers.admin import router as admin_router
from app.routers.auth import router as auth_router

__all__ = [
    "articles_router",
    "categories_router",
    "tags_router",
    "admin_router",
    "auth_router",
]
