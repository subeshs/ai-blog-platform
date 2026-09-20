import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.client.blog_client import BlogClient


@pytest.mark.asyncio
async def test_blog_client_authenticate():
    client = BlogClient(base_url="http://mockblog:8000/api")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = MagicMock(return_value={"access_token": "mock_jwt_token", "token_type": "bearer"})
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_response):
        token = await client.authenticate()
        assert token == "mock_jwt_token"
        assert client._token == "mock_jwt_token"


@pytest.mark.asyncio
async def test_blog_client_get_categories():
    client = BlogClient(base_url="http://mockblog:8000/api")
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = MagicMock(return_value=[
        {"id": 1, "name": "Technology", "slug": "technology"},
        {"id": 2, "name": "Politics", "slug": "politics"},
    ])
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=mock_response):
        categories = await client.get_categories()
        assert len(categories) == 2
        assert categories[0]["name"] == "Technology"


@pytest.mark.asyncio
async def test_blog_client_create_article():
    client = BlogClient(base_url="http://mockblog:8000/api")
    client._token = "cached_test_token"

    mock_response = MagicMock()
    mock_response.status_code = 201
    mock_response.json = MagicMock(return_value={
        "id": 42,
        "title": "Quantum Error Mitigation",
        "slug": "quantum-error-mitigation",
        "status": "AI_DRAFT",
    })
    mock_response.raise_for_status = MagicMock()

    payload = {
        "title": "Quantum Error Mitigation",
        "content_markdown": "## Content\n\nDeep analysis...",
    }

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_response) as mock_post:
        result = await client.create_article(payload)
        assert result["id"] == 42
        assert result["status"] == "AI_DRAFT"
        # Verify status is forced to AI_DRAFT in the sent payload
        sent_payload = mock_post.call_args[1]["json"]
        assert sent_payload["status"] == "AI_DRAFT"
