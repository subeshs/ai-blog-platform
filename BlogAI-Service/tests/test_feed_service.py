import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.feed_service import FeedService


@pytest.mark.asyncio
async def test_fetch_google_news_parsing():
    service = FeedService()

    mock_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0">
        <channel>
            <title>Google News</title>
            <item>
                <title>Global Climate Accord Reached at Summit</title>
                <link>https://news.google.com/articles/CAIiE123</link>
                <pubDate>Sun, 20 Sep 2026 10:00:00 GMT</pubDate>
                <description>&lt;a href="..."&gt;Leaders agree on new emission targets&lt;/a&gt;</description>
            </item>
        </channel>
    </rss>
    """
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.text = mock_xml

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=mock_res):
        results = await service.fetch_google_news(query="climate")
        assert len(results) == 1
        assert results[0]["title"] == "Global Climate Accord Reached at Summit"
        assert results[0]["source"] == "Google News"
        assert "Leaders agree" in results[0]["summary"]


@pytest.mark.asyncio
async def test_fetch_hacker_news_parsing():
    service = FeedService()

    mock_data = {
        "hits": [
            {
                "title": "Show HN: Fast Vector Index in Pure C",
                "url": "https://github.com/example/fastvector",
                "points": 340,
                "num_comments": 85,
                "created_at": "2026-09-20T08:00:00Z",
            }
        ]
    }
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json = MagicMock(return_value=mock_data)

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=mock_res):
        results = await service.fetch_hacker_news(query="vector")
        assert len(results) == 1
        assert results[0]["title"] == "Show HN: Fast Vector Index in Pure C"
        assert results[0]["source"] == "Hacker News"
        assert "340 points" in results[0]["summary"]


@pytest.mark.asyncio
async def test_aggregate_all_parallel():
    service = FeedService()
    
    with patch.object(service, "fetch_google_news", new_callable=AsyncMock, return_value=[{"title": "G1", "source": "Google News", "source_url": "http://g1"}]), \
         patch.object(service, "fetch_hacker_news", new_callable=AsyncMock, return_value=[{"title": "HN1", "source": "Hacker News", "source_url": "http://hn1"}]), \
         patch.object(service, "fetch_arxiv", new_callable=AsyncMock, return_value=[{"title": "A1", "source": "arXiv", "source_url": "http://a1"}]), \
         patch.object(service, "fetch_rss_feed", new_callable=AsyncMock, return_value=[]):
        
        aggregated = await service.aggregate_all(query="ai")
        assert len(aggregated) == 3
        titles = [item["title"] for item in aggregated]
        assert "G1" in titles
        assert "HN1" in titles
        assert "A1" in titles
