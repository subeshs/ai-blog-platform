import os
import html
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List, Union
import httpx

from app.config import settings, get_env_dynamic
from app.client.blog_client import blog_client
from app.services.notification_service import notification_service

logger = logging.getLogger("blog_ai_service.telegram_bot")


class TelegramBotService:
    """
    Autonomous Long-Polling Telegram Bot service for editorial review and 1-click publishing.
    Runs asynchronously without requiring webhooks, open ports, or public domains.
    """

    def __init__(self):
        self._running: bool = False
        self._task: Optional[asyncio.Task] = None
        self._offset: int = 0
        self._last_token_seen: str = ""

    @property
    def bot_token(self) -> str:
        return get_env_dynamic("TELEGRAM_BOT_TOKEN")

    @property
    def chat_id(self) -> str:
        return get_env_dynamic("TELEGRAM_CHAT_ID")

    @property
    def is_configured(self) -> bool:
        return bool(self.bot_token and settings.TELEGRAM_BOT_ENABLED)

    def is_authorized(self, user_id: int, chat_id: Union[int, str]) -> bool:
        """Check if sender is on the authorized editor whitelist."""
        allowed: List[str] = []
        configured_chat_id = self.chat_id
        if configured_chat_id:
            allowed.append(str(configured_chat_id).strip())
        if settings.TELEGRAM_ALLOWED_USERS:
            for u in settings.TELEGRAM_ALLOWED_USERS.split(","):
                if u.strip():
                    allowed.append(u.strip())

        # If whitelist is empty, we only allow /start so user can discover their chat_id
        if not allowed:
            return False

        return str(user_id) in allowed or str(chat_id) in allowed

    async def start(self):
        """Start the long-polling background worker."""
        if not settings.TELEGRAM_BOT_ENABLED:
            logger.info("Telegram Bot is disabled via TELEGRAM_BOT_ENABLED=false; skipping.")
            return

        if self._running:
            logger.info("Telegram Bot polling is already active.")
            return

        self._running = True
        self._task = asyncio.create_task(self._poll_loop(), name="telegram_bot_poller")
        logger.info("Started Telegram Bot Long-Polling background daemon.")

    async def stop(self):
        """Stop the polling loop gracefully."""
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Stopped Telegram Bot Long-Polling daemon.")

    async def _poll_loop(self):
        """Main long-polling loop making outbound HTTPS requests to api.telegram.org."""
        logger.info("Telegram polling daemon loop initialized.")
        while self._running:
            token = self.bot_token
            if not token:
                await asyncio.sleep(2)
                continue

            if token != self._last_token_seen:
                self._last_token_seen = token
                logger.info("Telegram Bot token detected! Connecting to Telegram Bot API...")

            url = f"https://api.telegram.org/bot{token}/getUpdates"
            params = {
                "offset": self._offset,
                "timeout": 20,
                "allowed_updates": ["message", "callback_query"],
            }

            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    res = await client.get(url, params=params)
                    if res.status_code == 200:
                        data = res.json()
                        updates = data.get("result", [])
                        for update in updates:
                            self._offset = update["update_id"] + 1
                            try:
                                await self.process_update(update)
                            except Exception as u_err:
                                logger.error("Error processing update %s: %s", update.get("update_id"), u_err)
                    elif res.status_code in (401, 404):
                        logger.warning(
                            "Telegram Bot token invalid or bot not found (%d). Pausing polling for 30s.",
                            res.status_code,
                        )
                        await asyncio.sleep(30)
                    elif res.status_code == 409:
                        logger.warning("Telegram 409 Conflict: Another bot instance is polling. Backing off 10s.")
                        await asyncio.sleep(10)
                    else:
                        logger.warning("Telegram getUpdates returned status %d: %s", res.status_code, res.text)
                        await asyncio.sleep(5)
            except httpx.RequestError as req_err:
                logger.debug("Telegram polling network timeout/drop (retrying): %s", req_err)
                await asyncio.sleep(3)
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error("Unexpected error in Telegram polling loop: %s", exc)
                await asyncio.sleep(5)

    async def process_update(self, update: Dict[str, Any]):
        """Route incoming updates to appropriate handlers."""
        # 1. Handle Inline Button Clicks (Callback Queries)
        if "callback_query" in update:
            await self._handle_callback_query(update["callback_query"])
            return

        # 2. Handle Text Messages & Slash Commands
        if "message" in update and "text" in update["message"]:
            await self._handle_message(update["message"])
            return

    async def _handle_callback_query(self, cq: Dict[str, Any]):
        """Handle button taps: [ ✅ Approve & Publish ] or [ ❌ Reject / Archive ]."""
        cq_id = cq["id"]
        sender = cq.get("from", {})
        sender_id = sender.get("id")
        username = sender.get("username") or sender.get("first_name") or "Editor"
        data = cq.get("data", "")
        message = cq.get("message", {})
        chat_id = message.get("chat", {}).get("id")
        message_id = message.get("message_id")
        has_photo = "photo" in message

        logger.info("Received callback query '%s' from user %s (chat %s)", data, sender_id, chat_id)

        # Authorization check
        if not self.is_authorized(sender_id, chat_id):
            await notification_service.answer_callback_query(
                cq_id,
                text="⛔ Unauthorized: Your Telegram account is not on the editorial whitelist.",
                show_alert=True,
            )
            logger.warning("Unauthorized button tap from user_id=%s", sender_id)
            return

        parts = data.split(":", 1)
        action = parts[0]
        payload = parts[1] if len(parts) > 1 else ""

        # --- ACTION: SYNTHESIZE TOPIC WITH AI ---
        if action in ("synth_topic", "synth_title"):
            await notification_service.answer_callback_query(
                cq_id,
                text="🚀 AI Writer started! Researching and drafting article...",
                show_alert=False,
            )
            asyncio.create_task(
                self._synthesize_topic_worker(
                    action=action,
                    payload=payload,
                    chat_id=chat_id,
                    username=username,
                )
            )
            return

        if not payload.isdigit():
            await notification_service.answer_callback_query(cq_id, text="⚠️ Invalid action payload.")
            return

        article_id = int(payload)

        # --- ACTION: PUBLISH ---
        if action == "publish":
            try:
                published_article = await blog_client.publish_article(article_id)
                await notification_service.answer_callback_query(
                    cq_id,
                    text="🎉 Article Published Live Successfully!",
                    show_alert=False,
                )

                # Format in-place message replacement
                title = html.escape(published_article.get("title") or "Article")
                cat_obj = published_article.get("category")
                category = html.escape(cat_obj.get("name") if isinstance(cat_obj, dict) else published_article.get("category_name") or "General")
                slug = published_article.get("slug") or ""
                now_str = datetime.now(timezone.utc).strftime("%b %d, %Y, %H:%M UTC")

                frontend_url = settings.FRONTEND_URL.rstrip("/")
                if "://localhost" in frontend_url:
                    frontend_url = frontend_url.replace("://localhost", "://127.0.0.1")
                live_url = f"{frontend_url}/blog/{slug}" if slug else f"{frontend_url}/blog"

                updated_card_lines = [
                    "🎉 <b>ARTICLE PUBLISHED LIVE!</b>",
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━",
                    f"📝 <b>Title:</b> <b>{title}</b>",
                    f"📂 <b>Category:</b> <code>{category}</code>",
                    f"👤 <b>Reviewed & Approved by:</b> @{username}",
                    f"📅 <b>Published At:</b> <code>{now_str}</code>",
                    "🔒 <b>Status:</b> ✅ <code>PUBLISHED</code>",
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━",
                    f"🔗 <a href='{live_url}'>Click here to view live article on website</a>",
                ]
                updated_text = "\n".join(updated_card_lines)

                live_reply_markup = {
                    "inline_keyboard": [
                        [{"text": "🌐 View Live Article", "url": live_url}]
                    ]
                }

                if has_photo:
                    await notification_service.edit_message_caption(
                        chat_id=chat_id,
                        message_id=message_id,
                        caption=updated_text,
                        reply_markup=live_reply_markup,
                    )
                else:
                    await notification_service.edit_message_text(
                        chat_id=chat_id,
                        message_id=message_id,
                        text=updated_text,
                        reply_markup=live_reply_markup,
                    )
                logger.info("Successfully published and updated card for article #%d", article_id)

            except Exception as exc:
                logger.error("Failed to publish article #%d via Telegram: %s", article_id, exc)
                await notification_service.answer_callback_query(
                    cq_id,
                    text=f"❌ Failed to publish article: {str(exc)}",
                    show_alert=True,
                )

        # --- ACTION: ARCHIVE / REJECT ---
        elif action == "archive":
            try:
                archived_article = await blog_client.archive_article(article_id)
                await notification_service.answer_callback_query(
                    cq_id,
                    text="Article has been archived and dismissed.",
                    show_alert=False,
                )

                title = html.escape(archived_article.get("title") or "Article")
                archived_lines = [
                    "❌ <b>ARTICLE REJECTED & ARCHIVED</b>",
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━",
                    f"📝 <b>Title:</b> <b>{title}</b>",
                    f"👤 <b>Dismissed by:</b> @{username}",
                    "🔒 <b>Status:</b> <code>ARCHIVED</code>",
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━",
                    "<i>This draft has been moved to archives and will not be published.</i>",
                ]
                updated_text = "\n".join(archived_lines)

                # Remove action buttons
                empty_markup = {"inline_keyboard": []}

                if has_photo:
                    await notification_service.edit_message_caption(
                        chat_id=chat_id,
                        message_id=message_id,
                        caption=updated_text,
                        reply_markup=empty_markup,
                    )
                else:
                    await notification_service.edit_message_text(
                        chat_id=chat_id,
                        message_id=message_id,
                        text=updated_text,
                        reply_markup=empty_markup,
                    )
                logger.info("Successfully archived article #%d", article_id)

            except Exception as exc:
                logger.error("Failed to archive article #%d via Telegram: %s", article_id, exc)
                await notification_service.answer_callback_query(
                    cq_id,
                    text=f"❌ Failed to archive: {str(exc)}",
                    show_alert=True,
                )

    async def _synthesize_topic_worker(
        self,
        action: str,
        payload: str,
        chat_id: Any,
        username: str = "Editor",
    ):
        """Background worker that queries topic data, runs AI synthesis pipeline, and sends review card."""
        from app.database import get_db_context
        from app.models.topic import CachedTopic
        from app.services.synthesis_service import synthesis_service

        topic_title = payload
        reference_urls: List[str] = []
        category_suggestion: Optional[str] = None

        if action == "synth_topic" and payload.isdigit():
            topic_id = int(payload)
            try:
                with get_db_context() as db:
                    cached_topic = db.query(CachedTopic).filter(CachedTopic.id == topic_id).first()
                    if cached_topic:
                        topic_title = cached_topic.title
                        if cached_topic.source_url:
                            reference_urls.append(cached_topic.source_url)
                        if cached_topic.category_suggestion:
                            category_suggestion = cached_topic.category_suggestion
            except Exception as db_err:
                logger.warning("Could not query CachedTopic #%s: %s", payload, db_err)

        # Notify chat that generation has started
        cat_badge = f"<code>{html.escape(category_suggestion)}</code>" if category_suggestion else "<code>Technology</code>"
        wait_lines = [
            "⚙️ <b>AI Article Writer Initiated</b>",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━",
            f"📝 <b>Topic:</b> <b>{html.escape(topic_title)}</b>",
            f"📂 <b>Target Category:</b> {cat_badge}",
            f"👤 <b>Triggered by:</b> @{username}",
            "",
            "⏳ <i>Scraping reference content, extracting verified facts, and synthesizing technical draft...</i>",
            "<i>You will receive the interactive Editorial Review Card once ready (~15-25s)!</i>",
        ]
        await notification_service.send_message("\n".join(wait_lines), chat_id=str(chat_id))

        try:
            created_draft = await synthesis_service.run_pipeline(
                topic_title=topic_title,
                reference_urls=reference_urls,
                category_name=category_suggestion,
                auto_save=True,
                telegram_chat_id=str(chat_id),
            )
            logger.info("Successfully synthesized draft #%s for topic '%s'", created_draft.get("id"), topic_title)
        except Exception as exc:
            logger.error("Synthesis worker failed for topic '%s': %s", topic_title, exc, exc_info=True)
            err_msg = [
                f"❌ <b>AI Synthesis Failed</b> for topic: <b>{html.escape(topic_title)}</b>",
                f"⚠️ <b>Error:</b> <code>{html.escape(str(exc))}</code>",
                "",
                "Please try again or select another topic using <code>/topics</code>.",
            ]
            await notification_service.send_message("\n".join(err_msg), chat_id=str(chat_id))

    async def _handle_message(self, message: Dict[str, Any]):
        """Handle slash commands like /start, /pending, /publish, /stats, /topics, /write, /help."""
        chat_id = message.get("chat", {}).get("id")
        sender = message.get("from", {})
        sender_id = sender.get("id")
        user_name = sender.get("first_name", "Editor")
        text = message.get("text", "").strip()

        logger.info("Received Telegram message '%s' from %s (chat %s)", text, sender_id, chat_id)

        # Command: /start or /help
        if text.startswith("/start") or text.startswith("/help"):
            is_auth = self.is_authorized(sender_id, chat_id)
            status_badge = "✅ Authorized Editor" if is_auth else "⚠️ Unregistered (Need to add Chat ID)"

            lines = [
                f"👋 <b>Welcome to the AI Blog Editorial Bot, {html.escape(user_name)}!</b>",
                "━━━━━━━━━━━━━━━━━━━━━━━━━━",
                f"🆔 <b>Your Chat ID:</b> <code>{chat_id}</code>",
                f"👤 <b>Your User ID:</b> <code>{sender_id}</code>",
                f"🛡️ <b>Access Status:</b> {status_badge}",
                "",
                "📋 <b>Setup Instructions:</b>",
                "Ensure this is set in your <code>BlogAI-Service/.env</code>:",
                f"<code>TELEGRAM_CHAT_ID={chat_id}</code>",
                "",
                "🛠️ <b>Available Commands:</b>",
                "• <code>/topics</code> - View latest discovered topics and write directly with AI",
                "• <code>/write &lt;topic&gt;</code> - Have AI research and draft any topic on demand",
                "• <code>/pending</code> - List pending AI drafts waiting for review",
                "• <code>/publish &lt;id&gt;</code> - Publish an article directly by ID",
                "• <code>/stats</code> - View blog publication & category metrics",
                "• <code>/help</code> - Show this assistance guide",
                "━━━━━━━━━━━━━━━━━━━━━━━━━━",
                "<i>Whenever an article draft is synthesized, you'll receive a review card with a 1-click [ ✅ Approve & Publish ] button right here!</i>",
            ]
            await notification_service.send_message("\n".join(lines), chat_id=str(chat_id))
            return

        # For all other commands, verify authorization
        if not self.is_authorized(sender_id, chat_id):
            lines = [
                "⛔ <b>Access Restricted</b>",
                "",
                f"Your Telegram Chat ID <code>{chat_id}</code> is not registered on the editorial whitelist.",
                "Please configure <code>TELEGRAM_CHAT_ID</code> in <code>BlogAI-Service/.env</code>.",
            ]
            await notification_service.send_message("\n".join(lines), chat_id=str(chat_id))
            return

        # Command: /topics
        if text.startswith("/topics"):
            from app.database import get_db_context
            from app.models.topic import CachedTopic
            try:
                with get_db_context() as db:
                    cached_list = db.query(CachedTopic).order_by(CachedTopic.score.desc()).limit(5).all()
                    if not cached_list:
                        await notification_service.send_message(
                            "ℹ️ <b>No cached topics found yet.</b>\n"
                            "Topic discovery runs automatically on schedule, or you can request AI to write any topic with:\n"
                            "<code>/write &lt;your topic idea&gt;</code>",
                            chat_id=str(chat_id),
                        )
                        return

                    topics_data = [
                        {
                            "id": t.id,
                            "title": t.title,
                            "score": t.score,
                            "source": t.source,
                            "source_url": t.source_url,
                            "category_suggestion": t.category_suggestion,
                        }
                        for t in cached_list
                    ]
                await notification_service.notify_topics_discovered(
                    keyword="Curated Top Topics",
                    topics=topics_data,
                    min_score=50,
                    chat_id=str(chat_id),
                )
            except Exception as exc:
                logger.error("Failed to fetch topics: %s", exc)
                await notification_service.send_message(f"❌ Failed to query cached topics: {html.escape(str(exc))}", chat_id=str(chat_id))
            return

        # Command: /write <topic>
        if text.startswith("/write"):
            parts = text.split(maxsplit=1)
            if len(parts) < 2 or not parts[1].strip():
                await notification_service.send_message(
                    "⚠️ <b>Usage:</b> <code>/write &lt;topic idea or title&gt;</code>\n"
                    "Example: <code>/write Quantum Computing Breakthroughs in 2026</code>",
                    chat_id=str(chat_id),
                )
                return
            custom_topic = parts[1].strip()
            asyncio.create_task(
                self._synthesize_topic_worker(
                    action="synth_title",
                    payload=custom_topic,
                    chat_id=chat_id,
                    username=user_name,
                )
            )
            return

        # Command: /pending
        if text.startswith("/pending"):
            drafts = await blog_client.get_pending_drafts(limit=5)
            if not drafts:
                await notification_service.send_message(
                    "✅ <b>All caught up!</b>\nThere are currently no pending <code>AI_DRAFT</code> articles waiting for review.",
                    chat_id=str(chat_id),
                )
                return

            await notification_service.send_message(
                f"📋 <b>Found {len(drafts)} Pending Draft(s) Awaiting Review:</b>",
                chat_id=str(chat_id),
            )
            for draft in drafts:
                await notification_service.notify_article_drafted(draft, chat_id=str(chat_id))
                await asyncio.sleep(0.5)
            return

        # Command: /publish <id>
        if text.startswith("/publish"):
            parts = text.split()
            if len(parts) < 2 or not parts[1].isdigit():
                await notification_service.send_message(
                    "⚠️ <b>Usage:</b> <code>/publish &lt;article_id&gt;</code>\nExample: <code>/publish 42</code>",
                    chat_id=str(chat_id),
                )
                return

            art_id = int(parts[1])
            try:
                published = await blog_client.publish_article(art_id)
                title = html.escape(published.get("title") or "Article")
                slug = published.get("slug") or ""
                frontend_url = settings.FRONTEND_URL.rstrip("/")
                if "://localhost" in frontend_url:
                    frontend_url = frontend_url.replace("://localhost", "://127.0.0.1")
                live_url = f"{frontend_url}/blog/{slug}" if slug else f"{frontend_url}/blog"

                lines = [
                    f"🎉 <b>Article #{art_id} Published Live!</b>",
                    f"📝 <b>Title:</b> <b>{title}</b>",
                    f"🔗 <a href='{live_url}'>View Article on Website</a>",
                ]
                markup = {
                    "inline_keyboard": [
                        [{"text": "🌐 View Live Article", "url": live_url}]
                    ]
                }
                await notification_service.send_message("\n".join(lines), reply_markup=markup, chat_id=str(chat_id))
            except Exception as exc:
                await notification_service.send_message(
                    f"❌ <b>Failed to publish #{art_id}:</b> {html.escape(str(exc))}",
                    chat_id=str(chat_id),
                )
            return

        # Command: /stats
        if text.startswith("/stats"):
            try:
                stats = await blog_client.get_stats()
                lines = [
                    "📊 <b>Blog Platform Content Stats:</b>",
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━",
                    f"📝 <b>Total Articles:</b> <code>{stats.get('total_articles', 0)}</code>",
                    f"✅ <b>Published:</b> <code>{stats.get('published_articles', 0)}</code>",
                    f"⏳ <b>AI Drafts Pending:</b> <code>{stats.get('ai_draft_articles', 0)}</code>",
                    f"📂 <b>Categories:</b> <code>{stats.get('total_categories', 0)}</code>",
                    f"🏷️ <b>Tags:</b> <code>{stats.get('total_tags', 0)}</code>",
                    f"👥 <b>Editorial Users:</b> <code>{stats.get('total_users', 0)}</code>",
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━",
                ]
                await notification_service.send_message("\n".join(lines), chat_id=str(chat_id))
            except Exception as exc:
                await notification_service.send_message(f"❌ Failed to fetch stats: {html.escape(str(exc))}", chat_id=str(chat_id))
            return


telegram_bot_service = TelegramBotService()
