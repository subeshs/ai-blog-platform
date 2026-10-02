import logging
from typing import List, Dict, Any, Optional
import httpx
from app.config import settings

logger = logging.getLogger("blog_ai_service.blog_client")


class BlogClient:
    """Asynchronous HTTP client for interacting with BlogApp's REST API."""

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = (base_url or settings.BLOG_API_URL).rstrip("/")
        self.admin_email = settings.BLOG_ADMIN_EMAIL
        self.admin_password = settings.BLOG_ADMIN_PASSWORD
        self._token: Optional[str] = None

    async def authenticate(self) -> str:
        """Authenticate as admin against BlogApp and return JWT access token."""
        url = f"{self.base_url}/auth/login"
        payload = {
            "email": self.admin_email,
            "password": self.admin_password,
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                res = await client.post(url, json=payload)
                res.raise_for_status()
                data = res.json()
                self._token = data.get("access_token")
                logger.info("Successfully authenticated with BlogApp as %s", self.admin_email)
                return self._token
            except Exception as exc:
                logger.error("Failed to authenticate with BlogApp: %s", exc)
                raise RuntimeError(f"BlogApp authentication failed: {exc}") from exc

    async def _get_auth_headers(self) -> Dict[str, str]:
        """Ensure token exists and return Authorization headers."""
        if not self._token:
            await self.authenticate()
        return {
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "application/json",
        }

    async def get_categories(self) -> List[Dict[str, Any]]:
        """Fetch all categories defined in BlogApp."""
        url = f"{self.base_url}/categories"
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                res = await client.get(url)
                res.raise_for_status()
                return res.json()
            except Exception as exc:
                logger.warning("Could not fetch categories from BlogApp: %s", exc)
                return []

    async def get_existing_articles(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Fetch existing published, draft, and AI-draft articles for true deduplication checking."""
        # First attempt: query admin endpoint to capture DRAFT, AI_DRAFT, and PUBLISHED
        try:
            headers = await self._get_auth_headers()
            url = f"{self.base_url}/admin/articles?page=1&page_size={limit}"
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(url, headers=headers)
                if res.status_code == 200:
                    data = res.json()
                    return data.get("items", [])
        except Exception as exc:
            logger.debug("Could not fetch admin articles for deduplication, trying public fallback: %s", exc)

        # Fallback: query public articles endpoint
        url = f"{self.base_url}/articles?page=1&page_size={limit}"
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                res = await client.get(url)
                res.raise_for_status()
                data = res.json()
                return data.get("items", [])
            except Exception as exc:
                logger.warning("Could not fetch articles from BlogApp: %s", exc)
                return []

    async def create_article(self, article_payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Submit a new synthesized article to BlogApp with status='AI_DRAFT'.
        Payload conforms to ArticleCreate schema.
        """
        url = f"{self.base_url}/admin/articles"
        # Guarantee AI_DRAFT status
        article_payload["status"] = "AI_DRAFT"

        headers = await self._get_auth_headers()
        async with httpx.AsyncClient(timeout=15.0) as client:
            res = await client.post(url, json=article_payload, headers=headers)
            if res.status_code == 401:
                # Token may have expired, re-authenticate once
                logger.info("Received 401 from BlogApp, refreshing token...")
                await self.authenticate()
                headers = await self._get_auth_headers()
                res = await client.post(url, json=article_payload, headers=headers)

            res.raise_for_status()
            logger.info("Successfully created AI_DRAFT article: %s", article_payload.get("title"))
            return res.json()


blog_client = BlogClient()
