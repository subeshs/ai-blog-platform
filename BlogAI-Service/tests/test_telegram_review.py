import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.client.blog_client import BlogClient
from app.services.notification_service import NotificationService
from app.services.telegram_bot_service import TelegramBotService
from app.config import settings


@pytest.mark.asyncio
async def test_blog_client_publish_and_archive():
    client = BlogClient(base_url="http://mockblog:8000/api")
    client._token = "mock_token"

    # Test publish
    mock_publish_resp = MagicMock()
    mock_publish_resp.status_code = 200
    mock_publish_resp.json = MagicMock(return_value={
        "id": 42,
        "title": "Autonomous Agents",
        "slug": "autonomous-agents",
        "status": "PUBLISHED",
    })
    mock_publish_resp.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_publish_resp) as mock_post:
        res = await client.publish_article(42)
        assert res["id"] == 42
        assert res["status"] == "PUBLISHED"
        assert "/admin/articles/42/publish" in mock_post.call_args[0][0]

    # Test archive
    mock_archive_resp = MagicMock()
    mock_archive_resp.status_code = 200
    mock_archive_resp.json = MagicMock(return_value={
        "id": 42,
        "title": "Autonomous Agents",
        "status": "ARCHIVED",
    })
    mock_archive_resp.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_archive_resp) as mock_post:
        res = await client.archive_article(42)
        assert res["id"] == 42
        assert res["status"] == "ARCHIVED"
        assert "/admin/articles/42/archive" in mock_post.call_args[0][0]


@pytest.mark.asyncio
async def test_blog_client_get_pending_drafts():
    client = BlogClient(base_url="http://mockblog:8000/api")
    client._token = "mock_token"

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.is_success = True
    mock_resp.json = MagicMock(return_value={
        "items": [
            {"id": 101, "title": "Draft 1", "status": "AI_DRAFT"},
            {"id": 102, "title": "Draft 2", "status": "AI_DRAFT"},
        ],
        "total": 2,
    })

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=mock_resp) as mock_get:
        drafts = await client.get_pending_drafts(limit=5)
        assert len(drafts) == 2
        assert drafts[0]["id"] == 101
        assert "status=AI_DRAFT" in mock_get.call_args[0][0]


@pytest.mark.asyncio
async def test_notification_service_review_card():
    notifier = NotificationService()

    # Mock settings
    with patch.object(settings, "TELEGRAM_BOT_TOKEN", "mock_bot_token"), \
         patch.object(settings, "TELEGRAM_CHAT_ID", "123456789"), \
         patch.object(settings, "NOTIFY_ON_DRAFT", True), \
         patch.object(settings, "FRONTEND_URL", "http://localhost:3000"):

        article_payload = {
            "id": 99,
            "title": "Quantum Computing Breakthroughs",
            "excerpt": "New algorithms accelerate fault tolerance.",
            "category_name": "Technology",
            "reading_time_minutes": 5,
            "slug": "quantum-computing-breakthroughs",
            "hero_image_url": None,
        }

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.is_success = True
        mock_resp.json = MagicMock(return_value={"ok": True, "result": {"message_id": 777}})

        with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_resp) as mock_post:
            sent = await notifier.notify_article_drafted(article_payload)
            assert sent is True

            # Inspect payload sent to api.telegram.org/bot.../sendMessage
            sent_json = mock_post.call_args[1]["json"]
            assert sent_json["chat_id"] == "123456789"
            assert "EDITORIAL REVIEW REQUIRED" in sent_json["text"]
            assert "Quantum Computing Breakthroughs" in sent_json["text"]

            # Verify inline keyboard has publish and preview buttons
            keyboard = sent_json["reply_markup"]["inline_keyboard"]
            assert keyboard[0][0]["text"] == "✅ Approve & Publish"
            assert keyboard[0][0]["callback_data"] == "publish:99"
            assert keyboard[1][0]["text"] == "✏️ Admin Preview"
            assert "http://127.0.0.1:3000/admin/articles/99/edit" in keyboard[1][0]["url"]


@pytest.mark.asyncio
async def test_telegram_bot_callback_publish():
    bot = TelegramBotService()

    with patch.object(settings, "TELEGRAM_BOT_TOKEN", "mock_token"), \
         patch.object(settings, "TELEGRAM_CHAT_ID", "123456789"), \
         patch.object(settings, "TELEGRAM_BOT_ENABLED", True), \
         patch.object(settings, "FRONTEND_URL", "http://localhost:3000"):

        # Verify authorization
        assert bot.is_authorized(123456789, "123456789") is True
        assert bot.is_authorized(999999999, "999999999") is False

        # Mock update for callback query: publish:42
        update = {
            "update_id": 1,
            "callback_query": {
                "id": "cq_123",
                "from": {"id": 123456789, "username": "test_editor"},
                "message": {
                    "message_id": 555,
                    "chat": {"id": 123456789},
                    "text": "Review Card...",
                },
                "data": "publish:42",
            }
        }

        mock_article = {
            "id": 42,
            "title": "AI in 2026",
            "slug": "ai-in-2026",
            "status": "PUBLISHED",
            "category": {"name": "AI"},
        }

        with patch("app.services.telegram_bot_service.blog_client.publish_article", new_callable=AsyncMock, return_value=mock_article) as mock_pub, \
             patch("app.services.telegram_bot_service.notification_service.answer_callback_query", new_callable=AsyncMock, return_value=True) as mock_ack, \
             patch("app.services.telegram_bot_service.notification_service.edit_message_text", new_callable=AsyncMock, return_value=True) as mock_edit:

            await bot.process_update(update)

            # Verified: blog_client.publish_article called
            mock_pub.assert_called_once_with(42)
            # Verified: callback query acknowledged
            mock_ack.assert_called_once()
            # Verified: message edited in-place with LIVE badge & direct url
            mock_edit.assert_called_once()
            edit_args = mock_edit.call_args[1]
            assert "ARTICLE PUBLISHED LIVE!" in edit_args["text"]
            assert "@test_editor" in edit_args["text"]
            assert edit_args["reply_markup"]["inline_keyboard"][0][0]["url"] == "http://127.0.0.1:3000/blog/ai-in-2026"


@pytest.mark.asyncio
async def test_telegram_bot_unauthorized_callback():
    bot = TelegramBotService()

    with patch.object(settings, "TELEGRAM_BOT_TOKEN", "mock_token"), \
         patch.object(settings, "TELEGRAM_CHAT_ID", "123456789"), \
         patch.object(settings, "TELEGRAM_BOT_ENABLED", True):

        unauth_update = {
            "update_id": 2,
            "callback_query": {
                "id": "cq_unauth",
                "from": {"id": 999999999, "username": "attacker"},
                "message": {
                    "message_id": 555,
                    "chat": {"id": 999999999},
                    "text": "Review Card...",
                },
                "data": "publish:42",
            }
        }

        with patch("app.services.telegram_bot_service.blog_client.publish_article", new_callable=AsyncMock) as mock_pub, \
             patch("app.services.telegram_bot_service.notification_service.answer_callback_query", new_callable=AsyncMock) as mock_ack:

            await bot.process_update(unauth_update)

            # Assert article was NOT published
            mock_pub.assert_not_called()
            # Assert alert warning sent to user
            mock_ack.assert_called_once()
            assert "Unauthorized" in mock_ack.call_args[1]["text"]


@pytest.mark.asyncio
async def test_telegram_bot_start_command():
    bot = TelegramBotService()

    msg_update = {
        "update_id": 3,
        "message": {
            "message_id": 888,
            "chat": {"id": 987654321},
            "from": {"id": 987654321, "first_name": "Alice"},
            "text": "/start",
        }
    }

    with patch("app.services.telegram_bot_service.notification_service.send_message", new_callable=AsyncMock) as mock_send:
        await bot.process_update(msg_update)
        mock_send.assert_called_once()
        text_sent = mock_send.call_args[0][0]
        assert "Welcome to the AI Blog Editorial Bot, Alice" in text_sent
        assert "987654321" in text_sent


@pytest.mark.asyncio
async def test_telegram_bot_callback_synth_topic():
    bot = TelegramBotService()

    with patch.object(settings, "TELEGRAM_BOT_TOKEN", "mock_token"), \
         patch.object(settings, "TELEGRAM_CHAT_ID", "123456789"), \
         patch.object(settings, "TELEGRAM_BOT_ENABLED", True):

        update = {
            "update_id": 4,
            "callback_query": {
                "id": "cq_synth_1",
                "from": {"id": 123456789, "username": "chief_editor"},
                "message": {
                    "message_id": 999,
                    "chat": {"id": 123456789},
                    "text": "Topic Discovery Alert...",
                },
                "data": "synth_topic:7",
            }
        }

        with patch("app.services.telegram_bot_service.notification_service.answer_callback_query", new_callable=AsyncMock) as mock_ack, \
             patch.object(bot, "_synthesize_topic_worker", new_callable=AsyncMock) as mock_worker:

            await bot.process_update(update)

            # Check that answer_callback_query was fired
            mock_ack.assert_called_once()
            assert "AI Writer started" in mock_ack.call_args[1]["text"]

            # Give event loop a microsecond to dispatch the asyncio task
            import asyncio
            await asyncio.sleep(0.01)

            # Check that background worker was scheduled
            mock_worker.assert_called_once_with(
                action="synth_topic",
                payload="7",
                chat_id=123456789,
                username="chief_editor",
            )


@pytest.mark.asyncio
async def test_telegram_bot_synthesize_worker(db_session):
    from app.models.topic import CachedTopic
    bot = TelegramBotService()

    # Seed a cached topic in the test database
    topic = CachedTopic(
        id=77,
        title="WebAssembly Component Model in 2026",
        summary="A deep dive into WASI and Wasm components.",
        source="HackerNews",
        source_url="https://news.ycombinator.com/item?id=123",
        score=95,
        category_suggestion="Systems",
    )
    db_session.add(topic)
    db_session.commit()

    mock_article = {
        "id": 55,
        "title": "WebAssembly Component Model in 2026",
        "slug": "webassembly-component-model-in-2026",
        "status": "AI_DRAFT",
    }

    with patch("app.services.telegram_bot_service.notification_service.send_message", new_callable=AsyncMock) as mock_send, \
         patch("app.services.synthesis_service.synthesis_service.run_pipeline", new_callable=AsyncMock, return_value=mock_article) as mock_pipeline, \
         patch("app.database.get_db_context") as mock_get_db:

        # Point get_db to our test session fixture context manager
        from contextlib import contextmanager
        @contextmanager
        def _get_test_db():
            yield db_session

        mock_get_db.side_effect = _get_test_db

        await bot._synthesize_topic_worker(
            action="synth_topic",
            payload="77",
            chat_id=123456789,
            username="chief_editor",
        )

        # Verified: initial wait message sent
        assert mock_send.call_count >= 1
        initial_msg = mock_send.call_args_list[0][0][0]
        assert "AI Article Writer Initiated" in initial_msg
        assert "WebAssembly Component Model in 2026" in initial_msg

        # Verified: run_pipeline called with topic details and auto_save=True
        mock_pipeline.assert_called_once_with(
            topic_title="WebAssembly Component Model in 2026",
            reference_urls=["https://news.ycombinator.com/item?id=123"],
            category_name="Systems",
            auto_save=True,
            telegram_chat_id="123456789",
        )


@pytest.mark.asyncio
async def test_telegram_bot_write_command():
    bot = TelegramBotService()

    msg_update = {
        "update_id": 5,
        "message": {
            "message_id": 111,
            "chat": {"id": 123456789},
            "from": {"id": 123456789, "first_name": "Bob"},
            "text": "/write Quantum Machine Learning",
        }
    }

    with patch.object(settings, "TELEGRAM_CHAT_ID", "123456789"), \
         patch.object(bot, "_synthesize_topic_worker", new_callable=AsyncMock) as mock_worker:

        await bot.process_update(msg_update)
        import asyncio
        await asyncio.sleep(0.01)

        mock_worker.assert_called_once_with(
            action="synth_title",
            payload="Quantum Machine Learning",
            chat_id=123456789,
            username="Bob",
        )


@pytest.mark.asyncio
async def test_telegram_bot_topics_command(db_session):
    from app.models.topic import CachedTopic
    bot = TelegramBotService()

    topic = CachedTopic(
        id=88,
        title="Server-Driven UI in Flutter",
        summary="Building dynamic frontends with backend schemas.",
        source="Reddit",
        source_url="https://reddit.com/r/flutter/123",
        score=91,
        category_suggestion="Mobile",
    )
    db_session.add(topic)
    db_session.commit()

    msg_update = {
        "update_id": 6,
        "message": {
            "message_id": 222,
            "chat": {"id": 123456789},
            "from": {"id": 123456789, "first_name": "Bob"},
            "text": "/topics",
        }
    }

    from contextlib import contextmanager
    @contextmanager
    def _get_test_db():
        yield db_session

    with patch.object(settings, "TELEGRAM_CHAT_ID", "123456789"), \
         patch("app.database.get_db_context", side_effect=_get_test_db), \
         patch("app.services.telegram_bot_service.notification_service.notify_topics_discovered", new_callable=AsyncMock) as mock_notify:

        await bot.process_update(msg_update)
        mock_notify.assert_called_once()
        call_kwargs = mock_notify.call_args[1]
        assert call_kwargs["chat_id"] == "123456789"
        assert len(call_kwargs["topics"]) >= 1
        assert call_kwargs["topics"][0]["title"] == "Server-Driven UI in Flutter"


