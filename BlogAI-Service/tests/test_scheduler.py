import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.models.scheduler import SchedulerConfig
from app.services.notification_service import notification_service
from app.scheduler.engine import SchedulerEngine
from jobs.base import BaseJob, JobResult
from jobs.discover_topics import DiscoverTopicsJob



def test_scheduler_config_model(db_session):
    """Test SchedulerConfig JSON keywords serialization and defaults."""
    config = SchedulerConfig(
        id=1,
        is_enabled=False,
        interval_minutes=180,
    )
    config.set_keywords_list(["AI", "Quantum", "Energy"])
    db_session.add(config)
    db_session.commit()

    loaded = db_session.query(SchedulerConfig).filter(SchedulerConfig.id == 1).first()
    assert loaded is not None
    assert loaded.is_enabled is False
    assert loaded.interval_minutes == 180
    assert loaded.get_keywords_list() == ["AI", "Quantum", "Energy"]


def test_base_job_execution():
    """Test BaseJob and JobResult models."""
    class SampleJob(BaseJob):
        name = "sample"
        async def run(self, **kwargs):
            return JobResult(job_name=self.name, status="SUCCESS", data={"count": 5})

    job = SampleJob()
    import asyncio
    res = asyncio.run(job.run())
    assert res.status == "SUCCESS"
    assert res.data["count"] == 5


@pytest.mark.asyncio
async def test_discover_topics_job_run(db_session):
    """Test DiscoverTopicsJob execution with mocked feeds."""
    mock_items = [
        {
            "title": "Scheduled Breakthrough in AI",
            "summary": "Researchers announce new findings.",
            "source": "Google News",
            "source_url": "https://example.com/ai-breakthrough",
            "published_at": "2026-09-22T00:00:00Z",
        }
    ]

    with patch("app.services.feed_service.feed_service.aggregate_all", new_callable=AsyncMock) as mock_feed, \
         patch("app.client.blog_client.blog_client.get_existing_articles", new_callable=AsyncMock) as mock_articles, \
         patch("app.services.notification_service.notification_service.notify_topics_discovered", new_callable=AsyncMock) as mock_notify:

        mock_feed.return_value = mock_items
        mock_articles.return_value = []
        mock_notify.return_value = True

        job = DiscoverTopicsJob()
        result = await job.run(query="AI Test", limit=5, db=db_session)

        assert result.status == "SUCCESS"
        assert result.data["total_topics_cached"] == 1
        assert "AI Test" in result.data["keywords_processed"]


def test_scheduler_api_endpoints(client):
    """Test /api/scheduler/config, /api/scheduler/toggle, and /api/scheduler/trigger."""
    # 1. Get initial config
    res = client.get("/api/scheduler/config")
    assert res.status_code == 200
    data = res.json()
    assert "is_enabled" in data
    assert "interval_minutes" in data
    assert "keywords" in data

    # 2. Toggle scheduler ON
    toggle_res = client.post("/api/scheduler/toggle", json={"is_enabled": True})
    assert toggle_res.status_code == 200
    assert toggle_res.json()["is_enabled"] is True

    # 3. Update interval and keywords
    update_res = client.post(
        "/api/scheduler/config",
        json={
            "interval_minutes": 120,
            "keywords": ["AI", "Clean Energy", "Robotics"],
        },
    )
    assert update_res.status_code == 200
    updated_data = update_res.json()
    assert updated_data["interval_minutes"] == 120
    assert updated_data["keywords"] == ["AI", "Clean Energy", "Robotics"]

    # 4. Trigger on-demand run
    trigger_res = client.post("/api/scheduler/trigger")
    assert trigger_res.status_code == 200
    assert trigger_res.json()["status"] == "TRIGGERED"

    # 5. Toggle scheduler OFF
    off_res = client.post("/api/scheduler/toggle", json={"is_enabled": False})
    assert off_res.status_code == 200
    assert off_res.json()["is_enabled"] is False


@pytest.mark.asyncio
async def test_notification_service_fallback():
    """Test notification_service handles missing Telegram keys gracefully."""
    # Ensure without credentials it returns False without raising exceptions
    res1 = await notification_service.send_message("Test message")
    assert res1 is False

    res2 = await notification_service.notify_topics_discovered("AI", [{"title": "Test", "score": 90}])
    assert res2 is False

    res3 = await notification_service.notify_article_drafted({"title": "Test Draft", "excerpt": "..."})
    assert res3 is False
