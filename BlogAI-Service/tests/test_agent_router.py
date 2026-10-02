from unittest.mock import AsyncMock, patch


def test_health_check(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["service"] == "BlogAI-Service"


def test_get_cached_topics_and_discover(client, db_session):
    mock_aggregated = [
        {
            "title": "Quantum Error Correction Advancements",
            "summary": "Recent experiments show quantum error mitigation works.",
            "source": "arXiv",
            "source_url": "https://arxiv.org/abs/2501.99999",
            "published_at": "2026-09-20T10:00:00Z",
        }
    ]

    with patch("app.services.feed_service.FeedService.aggregate_all", new_callable=AsyncMock, return_value=mock_aggregated), \
         patch("app.client.blog_client.BlogClient.get_existing_articles", new_callable=AsyncMock, return_value=[]):

        # Discover endpoint
        discover_res = client.post("/api/discover", json={"query": "quantum"})
        assert discover_res.status_code == 200
        topics = discover_res.json()
        assert len(topics) == 1
        assert topics[0]["title"] == "Quantum Error Correction Advancements"
        assert topics[0]["score"] > 50

        # Cached topics endpoint (< 100ms)
        cached_res = client.get("/api/topics?query=quantum")
        assert cached_res.status_code == 200
        cached_topics = cached_res.json()
        assert len(cached_topics) == 1
        assert cached_topics[0]["title"] == "Quantum Error Correction Advancements"


def test_generate_stream_sse(client):
    mock_created = {
        "id": 101,
        "title": "Quantum Error Correction Advancements",
        "slug": "quantum-error-correction-advancements",
        "status": "AI_DRAFT",
    }

    with patch("app.services.synthesis_service.SynthesisService.run_pipeline", new_callable=AsyncMock, return_value=mock_created) as mock_run:
        # Simulate pipeline invoking event callbacks
        async def fake_run_pipeline(*args, **kwargs):
            cb = kwargs.get("event_callback")
            if cb:
                await cb("scraping", {"message": "Scraping..."})
                await cb("completed", {"article_id": 101, "slug": "quantum", "title": "Quantum", "status": "AI_DRAFT"})
            return mock_created

        mock_run.side_effect = fake_run_pipeline

        res = client.post(
            "/api/generate-stream",
            json={
                "topic_title": "Quantum Error Correction Advancements",
                "reference_urls": ["https://arxiv.org/abs/2501.99999"],
                "tone_preset": "DEEP_DIVE",
            },
        )
        assert res.status_code == 200
        assert "text/event-stream" in res.headers["content-type"]
        body = res.text
        assert "event: scraping" in body
        assert "event: completed" in body


def test_save_draft_endpoint(client):
    mock_created = {
        "id": 105,
        "title": "Reviewed Quantum Post",
        "slug": "reviewed-quantum-post",
        "status": "AI_DRAFT",
    }

    with patch("app.client.blog_client.BlogClient.create_article", new_callable=AsyncMock, return_value=mock_created):
        res = client.post(
            "/api/save-draft",
            json={
                "title": "Reviewed Quantum Post",
                "excerpt": "A short excerpt",
                "content_markdown": "## Reviewed Content\n\nSome text here.",
                "category_id": 2,
                "sources": [{"title": "arXiv", "url": "https://arxiv.org"}],
                "tag_names": ["Quantum", "Hardware"],
                "hero_image_prompt": "Cinematic 3D render of quantum qubits",
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["id"] == 105
        assert data["status"] == "AI_DRAFT"
        assert data["slug"] == "reviewed-quantum-post"


def test_generate_image_endpoint(client):
    res = client.post(
        "/api/generate-image",
        json={"prompt": "Futuristic quantum computer in obsidian neon room"},
    )
    assert res.status_code == 200
    data = res.json()
    assert "image_url" in data
    assert "https://image.pollinations.ai/prompt/" in data["image_url"]
    assert data["prompt"] == "Futuristic quantum computer in obsidian neon room"


