import uuid
from datetime import datetime, timezone, timedelta
import logging
from typing import List, Dict, Any, Optional
import httpx
import jwt
from app.config import settings

logger = logging.getLogger("blog_ai_service.blog_client")


class BlogClient:
    """Asynchronous HTTP client for interacting with BlogApp's REST API using scoped M2M JWT tokens."""

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = (base_url or settings.BLOG_API_URL).rstrip("/")
        self.admin_email = settings.BLOG_ADMIN_EMAIL
        self.admin_password = settings.BLOG_ADMIN_PASSWORD
        self._token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None

    def get_m2m_token(self) -> str:
        """
        Mint or return an active Machine-to-Machine (M2M) JWT bearer token.
        Rotates automatically when within 60 seconds of expiration (15-min lifespan).
        """
        now = datetime.now(timezone.utc)
        if (
            self._token
            and self._token_expires_at
            and now < (self._token_expires_at - timedelta(seconds=60))
        ):
            return self._token

        # Mint new scoped M2M token
        expires_at = now + timedelta(minutes=15)
        payload = {
            "sub": "service:blog-ai",
            "iss": "blog-ai-service",
            "aud": "blog-core-backend",
            "role": "service",
            "scopes": ["articles:read", "articles:write", "categories:read"],
            "jti": uuid.uuid4().hex,
            "iat": int(now.timestamp()),
            "exp": int(expires_at.timestamp()),
        }
        self._token = jwt.encode(payload, settings.effective_jwt_secret, algorithm="HS256")
        self._token_expires_at = expires_at
        logger.debug("Minted fresh M2M service JWT token (expires in 15m)")
        return self._token

    async def authenticate(self) -> str:
        """Fallback interactive authentication using credentials."""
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
                self._token_expires_at = datetime.now(timezone.utc) + timedelta(days=7)
                logger.info("Successfully authenticated with BlogApp as %s", self.admin_email)
                return self._token
            except Exception as exc:
                logger.warning("Fallback credential login failed (%s); using M2M token", exc)
                return self.get_m2m_token()

    async def _get_auth_headers(self) -> Dict[str, str]:
        """Ensure token exists and return Authorization headers."""
        token = self.get_m2m_token()
        return {
            "Authorization": f"Bearer {token}",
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

    async def get_existing_articles(self, limit: int = 300) -> List[Dict[str, Any]]:
        """Fetch existing published, draft, and AI-draft articles for true deduplication checking."""
        # 1. Primary fast attempt: query ultra-lightweight /articles/titles (sub-5ms)
        try:
            url = f"{self.base_url}/articles/titles?limit={limit}"
            async with httpx.AsyncClient(timeout=8.0) as client:
                res = await client.get(url)
                if res.status_code == 200:
                    return res.json()
        except Exception as exc:
            logger.debug("Fast titles endpoint failed, trying admin/public fallback: %s", exc)

        # 2. Secondary attempt: query admin endpoint to capture DRAFT, AI_DRAFT, and PUBLISHED
        try:
            headers = await self._get_auth_headers()
            url = f"{self.base_url}/admin/articles?page=1&page_size={min(limit, 100)}"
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

    async def get_article(self, article_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve full article details by ID."""
        url = f"{self.base_url}/admin/articles/{article_id}"
        headers = await self._get_auth_headers()
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.get(url, headers=headers)
            if res.status_code == 401:
                await self.authenticate()
                headers = await self._get_auth_headers()
                res = await client.get(url, headers=headers)
            if res.status_code == 404:
                return None
            res.raise_for_status()
            return res.json()

    async def get_pending_drafts(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Fetch pending AI_DRAFT articles awaiting editorial approval."""
        url = f"{self.base_url}/admin/articles?status=AI_DRAFT&page=1&page_size={limit}"
        headers = await self._get_auth_headers()
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.get(url, headers=headers)
            if res.status_code == 401:
                await self.authenticate()
                headers = await self._get_auth_headers()
                res = await client.get(url, headers=headers)
            if res.is_success:
                data = res.json()
                return data.get("items", [])
            return []

    async def publish_article(self, article_id: int) -> Dict[str, Any]:
        """Approve and publish an article immediately via the admin publish endpoint."""
        url = f"{self.base_url}/admin/articles/{article_id}/publish"
        headers = await self._get_auth_headers()
        async with httpx.AsyncClient(timeout=15.0) as client:
            res = await client.post(url, headers=headers)
            if res.status_code == 401:
                await self.authenticate()
                headers = await self._get_auth_headers()
                res = await client.post(url, headers=headers)
            res.raise_for_status()
            logger.info("Successfully published article id=%d via BlogClient", article_id)
            return res.json()

    async def archive_article(self, article_id: int) -> Dict[str, Any]:
        """Reject and archive an article."""
        url = f"{self.base_url}/admin/articles/{article_id}/archive"
        headers = await self._get_auth_headers()
        async with httpx.AsyncClient(timeout=15.0) as client:
            res = await client.post(url, headers=headers)
            if res.status_code == 401:
                await self.authenticate()
                headers = await self._get_auth_headers()
                res = await client.post(url, headers=headers)
            res.raise_for_status()
            logger.info("Successfully archived article id=%d via BlogClient", article_id)
            return res.json()

    async def get_stats(self) -> Dict[str, Any]:
        """Fetch high-level dashboard and content stats."""
        url = f"{self.base_url}/admin/stats"
        headers = await self._get_auth_headers()
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.get(url, headers=headers)
            if res.status_code == 401:
                await self.authenticate()
                headers = await self._get_auth_headers()
                res = await client.get(url, headers=headers)
            if res.is_success:
                return res.json()
            return {}


blog_client = BlogClient()
