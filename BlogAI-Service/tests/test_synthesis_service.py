import pytest
from unittest.mock import AsyncMock, patch
from app.services.synthesis_service import SynthesisService
from app.providers.universal_provider import UniversalAIProvider


@pytest.mark.asyncio
async def test_synthesis_pipeline_preview_flow():
    """Verify that by default (auto_save=False), the pipeline emits 'preview' and does NOT call create_article."""
    service = SynthesisService()

    mock_scraped = [
        {
            "url": "https://arxiv.org/abs/2501.12345",
            "title": "Quantum Error Mitigation at Scale",
            "content": "This paper presents empirical findings on quantum error mitigation at scale.",
            "publisher": "arXiv",
            "success": True,
        }
    ]

    mock_categories = [
        {"id": 10, "name": "Technology", "slug": "technology"}
    ]

    mock_facts = {
        "core_thesis": "Empirical findings on quantum error mitigation at scale.",
        "key_facts": ["Reduces error by 3.4x."],
        "technical_metrics": {"latency": "3.4x"},
        "notable_quotes": [],
    }

    mock_markdown = {
        "title": "Quantum Error Mitigation at Scale",
        "excerpt": "A deep dive into quantum error mitigation.",
        "content_markdown": "## Architecture\n\nContent here...",
        "suggested_tags": ["Quantum", "Hardware"],
    }

    events = []
    async def track_event(event_type, data):
        events.append((event_type, data))

    with patch.object(service.scraper, "scrape_multiple", new_callable=AsyncMock, return_value=mock_scraped), \
         patch.object(service.blog_client, "get_categories", new_callable=AsyncMock, return_value=mock_categories), \
         patch.object(service.blog_client, "create_article", new_callable=AsyncMock) as mock_create, \
         patch.object(service.provider, "extract_facts", new_callable=AsyncMock, return_value=mock_facts), \
         patch.object(service.provider, "synthesize_markdown", new_callable=AsyncMock, return_value=mock_markdown):

        result = await service.run_pipeline(
            topic_title="Quantum Error Mitigation at Scale",
            reference_urls=["https://arxiv.org/abs/2501.12345"],
            tone_preset="DEEP_DIVE",
            category_name="Technology",
            event_callback=track_event,
            auto_save=False,
        )

        # In preview mode, create_article should NOT be called
        mock_create.assert_not_called()

        assert result["title"] == "Quantum Error Mitigation at Scale"
        assert result["status"] == "AI_DRAFT"
        assert result["category_id"] == 10
        assert len(result["sources"]) == 1

        # Verify event progression ends in preview, not completed/saving
        event_names = [e[0] for e in events]
        assert "scraping" in event_names
        assert "extracting" in event_names
        assert "synthesizing" in event_names
        assert "preview" in event_names
        assert "saving" not in event_names
        assert "completed" not in event_names


@pytest.mark.asyncio
async def test_synthesis_pipeline_auto_save_flow():
    """Verify that when auto_save=True, the pipeline calls create_article and emits 'completed'."""
    service = SynthesisService()

    mock_scraped = [
        {
            "url": "https://arxiv.org/abs/2501.12345",
            "title": "Quantum Error Mitigation at Scale",
            "content": "This paper presents empirical findings on quantum error mitigation at scale.",
            "publisher": "arXiv",
            "success": True,
        }
    ]

    mock_categories = [
        {"id": 10, "name": "Technology", "slug": "technology"}
    ]

    mock_created = {
        "id": 99,
        "title": "Quantum Error Mitigation at Scale",
        "slug": "quantum-error-mitigation-at-scale",
        "status": "AI_DRAFT",
    }

    mock_facts = {
        "core_thesis": "Empirical findings on quantum error mitigation at scale.",
        "key_facts": ["Reduces error by 3.4x."],
        "technical_metrics": {"latency": "3.4x"},
        "notable_quotes": [],
    }

    mock_markdown = {
        "title": "Quantum Error Mitigation at Scale",
        "excerpt": "A deep dive into quantum error mitigation.",
        "content_markdown": "## Architecture\n\nContent here...",
        "suggested_tags": ["Quantum", "Hardware"],
    }

    events = []
    async def track_event(event_type, data):
        events.append((event_type, data))

    with patch.object(service.scraper, "scrape_multiple", new_callable=AsyncMock, return_value=mock_scraped), \
         patch.object(service.blog_client, "get_categories", new_callable=AsyncMock, return_value=mock_categories), \
         patch.object(service.blog_client, "create_article", new_callable=AsyncMock, return_value=mock_created) as mock_create, \
         patch.object(service.provider, "extract_facts", new_callable=AsyncMock, return_value=mock_facts), \
         patch.object(service.provider, "synthesize_markdown", new_callable=AsyncMock, return_value=mock_markdown):

        result = await service.run_pipeline(
            topic_title="Quantum Error Mitigation at Scale",
            reference_urls=["https://arxiv.org/abs/2501.12345"],
            tone_preset="DEEP_DIVE",
            category_name="Technology",
            event_callback=track_event,
            auto_save=True,
        )

        assert result["id"] == 99
        assert result["status"] == "AI_DRAFT"

        # Verify create_article was called
        mock_create.assert_called_once()
        created_payload = mock_create.call_args[0][0]
        assert created_payload["status"] == "AI_DRAFT"
        assert created_payload["category_id"] == 10

        # Verify event progression includes saving and completed
        event_names = [e[0] for e in events]
        assert "scraping" in event_names
        assert "extracting" in event_names
        assert "synthesizing" in event_names
        assert "saving" in event_names
        assert "completed" in event_names


@pytest.mark.asyncio
async def test_universal_provider_raises_when_simulation_disabled():
    """Verify that when ALLOW_SIMULATION is False, LLM failures raise an exception instead of silently simulating."""
    provider = UniversalAIProvider()
    provider.allow_simulation = False
    provider._client = AsyncMock()
    provider._client.chat.completions.create.side_effect = Exception("Rate limit / 429 quota exceeded")

    with pytest.raises(Exception) as exc_info:
        await provider.extract_facts(["some content"], "Test Topic")

    assert "429 quota exceeded" in str(exc_info.value)

    with pytest.raises(Exception) as exc_info2:
        await provider.synthesize_markdown("Test Topic", {}, "DEEP_DIVE")

    assert "429 quota exceeded" in str(exc_info2.value)
