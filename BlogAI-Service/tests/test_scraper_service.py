import pytest
from unittest.mock import AsyncMock, patch
from app.services.scraper_service import ScraperService


@pytest.mark.asyncio
async def test_scrape_url_strips_noise_and_extracts_content():
    service = ScraperService(max_words=50)

    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Deep Learning Systems in Production</title>
        <meta property="og:site_name" content="TechDispatch">
    </head>
    <body>
        <nav><a href="/home">Home</a></nav>
        <header>Header content to remove</header>
        <article>
            <h1>Deep Learning Systems in Production</h1>
            <p>Deploying models in production requires robust monitoring and low latency pipelines.</p>
            <p>Continuous validation and error isolation prevent cascading failures.</p>
        </article>
        <footer>Copyright 2026</footer>
        <script>console.log("ad script");</script>
    </body>
    </html>
    """

    mock_res = AsyncMock()
    mock_res.status_code = 200
    mock_res.text = html

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=mock_res):
        result = await service.scrape_url("https://example.com/deep-learning")
        assert result["success"] is True
        assert result["title"] == "Deep Learning Systems in Production"
        assert result["publisher"] == "TechDispatch"
        assert "Deploying models in production" in result["content"]
        assert "Header content to remove" not in result["content"]
        assert "ad script" not in result["content"]
        assert "Copyright 2026" not in result["content"]


@pytest.mark.asyncio
async def test_density_cap_truncation():
    service = ScraperService(max_words=10)

    # 30 words content
    html = "<html><body><article>" + " ".join([f"word{i}" for i in range(30)]) + "</article></body></html>"

    mock_res = AsyncMock()
    mock_res.status_code = 200
    mock_res.text = html

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=mock_res):
        result = await service.scrape_url("https://example.com/dense")
        assert result["success"] is True
        assert "[Content truncated at density cap...]" in result["content"]
        # Words before truncation message should be capped at 10
        words_before_trunc = result["content"].split("[Content truncated")[0].split()
        assert len(words_before_trunc) == 10
