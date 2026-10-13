import os
import html
import logging
from typing import List, Dict, Any, Optional, Union
import httpx
from app.config import settings, get_env_dynamic

logger = logging.getLogger("blog_ai_service.notification_service")

UPLOADS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "uploads"))
HERO_IMAGES_DIR = os.path.join(UPLOADS_DIR, "hero_images")


class NotificationService:
    """
    Asynchronous notification dispatcher supporting Telegram Bot API
    with rich interactive keyboards, photo previews, in-place message updates,
    and callback queries. Gracefully falls back to logging if not configured.
    """

    @property
    def bot_token(self) -> str:
        return get_env_dynamic("TELEGRAM_BOT_TOKEN")

    @property
    def chat_id(self) -> str:
        return get_env_dynamic("TELEGRAM_CHAT_ID")

    @property
    def notify_on_discovery(self) -> bool:
        return settings.NOTIFY_ON_DISCOVERY

    @property
    def notify_on_draft(self) -> bool:
        return settings.NOTIFY_ON_DRAFT

    @property
    def is_telegram_configured(self) -> bool:
        return bool(self.bot_token and self.chat_id)

    async def send_message(
        self,
        text: str,
        parse_mode: str = "HTML",
        reply_markup: Optional[Dict[str, Any]] = None,
        chat_id: Optional[str] = None,
    ) -> bool:
        """Send a formatted text message to a Telegram chat, optionally with an inline keyboard."""
        target_chat_id = chat_id or self.chat_id
        if not self.bot_token or not target_chat_id:
            logger.debug("Telegram not configured, skipping notification: %s", text[:80])
            return False

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": target_chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": False,
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(url, json=payload)
                if res.is_success:
                    logger.info("Successfully sent Telegram message to %s", target_chat_id)
                    return True
                else:
                    logger.warning("Telegram sendMessage error (%d): %s", res.status_code, res.text)
                    return False
        except Exception as exc:
            logger.warning("Failed to send Telegram message: %s", exc)
            return False

    async def send_photo(
        self,
        photo: Union[str, bytes],
        caption: str,
        parse_mode: str = "HTML",
        reply_markup: Optional[Dict[str, Any]] = None,
        chat_id: Optional[str] = None,
        filename: str = "hero.png",
    ) -> bool:
        """
        Send a photo with caption and optional inline keyboard.
        Accepts remote URL string, local file path, or raw bytes.
        """
        target_chat_id = chat_id or self.chat_id
        if not self.bot_token or not target_chat_id:
            return False

        url = f"https://api.telegram.org/bot{self.bot_token}/sendPhoto"

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                # Case 1: Raw bytes
                if isinstance(photo, bytes):
                    files = {"photo": (filename, photo, "image/png")}
                    data = {
                        "chat_id": target_chat_id,
                        "caption": caption[:1024],
                        "parse_mode": parse_mode,
                    }
                    if reply_markup:
                        import json
                        data["reply_markup"] = json.dumps(reply_markup)
                    res = await client.post(url, data=data, files=files)
                # Case 2: Local file on disk
                elif isinstance(photo, str) and (os.path.isfile(photo) or photo.startswith("/uploads/")):
                    local_path = photo
                    if photo.startswith("/uploads/hero_images/"):
                        fname = photo.split("/")[-1]
                        local_path = os.path.join(HERO_IMAGES_DIR, fname)
                    if os.path.isfile(local_path):
                        with open(local_path, "rb") as f:
                            file_bytes = f.read()
                        files = {"photo": (os.path.basename(local_path), file_bytes, "image/png")}
                        data = {
                            "chat_id": target_chat_id,
                            "caption": caption[:1024],
                            "parse_mode": parse_mode,
                        }
                        if reply_markup:
                            import json
                            data["reply_markup"] = json.dumps(reply_markup)
                        res = await client.post(url, data=data, files=files)
                    else:
                        return await self.send_message(caption, parse_mode=parse_mode, reply_markup=reply_markup, chat_id=target_chat_id)
                # Case 3: Remote HTTP URL
                else:
                    payload = {
                        "chat_id": target_chat_id,
                        "photo": photo,
                        "caption": caption[:1024],
                        "parse_mode": parse_mode,
                    }
                    if reply_markup:
                        payload["reply_markup"] = reply_markup
                    res = await client.post(url, json=payload)

                if res.is_success:
                    logger.info("Successfully sent Telegram photo to %s", target_chat_id)
                    return True
                else:
                    logger.warning("Telegram sendPhoto failed (%d): %s. Falling back to text message.", res.status_code, res.text)
                    return await self.send_message(caption, parse_mode=parse_mode, reply_markup=reply_markup, chat_id=target_chat_id)
        except Exception as exc:
            logger.warning("Error in send_photo: %s. Falling back to text message.", exc)
            return await self.send_message(caption, parse_mode=parse_mode, reply_markup=reply_markup, chat_id=target_chat_id)

    async def answer_callback_query(
        self,
        callback_query_id: str,
        text: Optional[str] = None,
        show_alert: bool = False,
    ) -> bool:
        """Acknowledge button tap callback query to stop loading wheel on Telegram client."""
        if not self.bot_token:
            return False

        url = f"https://api.telegram.org/bot{self.bot_token}/answerCallbackQuery"
        payload = {"callback_query_id": callback_query_id, "show_alert": show_alert}
        if text:
            payload["text"] = text

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                res = await client.post(url, json=payload)
                return res.is_success
        except Exception as exc:
            logger.debug("Failed to answer callback query: %s", exc)
            return False

    async def edit_message_text(
        self,
        chat_id: Union[str, int],
        message_id: int,
        text: str,
        parse_mode: str = "HTML",
        reply_markup: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Edit an existing text message in-place."""
        if not self.bot_token:
            return False

        url = f"https://api.telegram.org/bot{self.bot_token}/editMessageText"
        payload = {
            "chat_id": chat_id,
            "message_id": message_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": False,
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(url, json=payload)
                if not res.is_success:
                    logger.warning("editMessageText failed (%d): %s", res.status_code, res.text)
                return res.is_success
        except Exception as exc:
            logger.warning("Failed to edit Telegram message: %s", exc)
            return False

    async def edit_message_caption(
        self,
        chat_id: Union[str, int],
        message_id: int,
        caption: str,
        parse_mode: str = "HTML",
        reply_markup: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Edit an existing photo caption in-place."""
        if not self.bot_token:
            return False

        url = f"https://api.telegram.org/bot{self.bot_token}/editMessageCaption"
        payload = {
            "chat_id": chat_id,
            "message_id": message_id,
            "caption": caption[:1024],
            "parse_mode": parse_mode,
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(url, json=payload)
                if not res.is_success:
                    logger.warning("editMessageCaption failed (%d): %s", res.status_code, res.text)
                return res.is_success
        except Exception as exc:
            logger.warning("Failed to edit Telegram caption: %s", exc)
            return False

    async def notify_topics_discovered(
        self,
        keyword: str,
        topics: List[Dict[str, Any]],
        min_score: int = 75,
        chat_id: Optional[str] = None,
    ) -> bool:
        """Format and send top discovered topics to Telegram."""
        if not self.notify_on_discovery or not topics:
            return False

        top_picks = [t for t in topics if t.get("score", 0) >= min_score][:3]
        if not top_picks:
            top_picks = topics[:2]

        lines = [
            "🚨 <b>Top Trending Topics Discovered</b>",
            f"🔍 <b>Keyword:</b> <code>{html.escape(keyword)}</code>",
            "",
        ]

        for i, topic in enumerate(top_picks, 1):
            title = html.escape(topic.get("title", ""))
            score = topic.get("score", 0)
            source = html.escape(topic.get("source", "Web"))
            url = topic.get("source_url", "")
            lines.append(f"{i}. <b>{title}</b>")
            lines.append(f"   🏆 <b>Score:</b> <code>{score}/100</code> | 📰 <b>Source:</b> {source}")
            if url:
                lines.append(f"   🔗 <a href='{url}'>Read Reference Source</a>")
            lines.append("")

        keyboard_buttons = []
        for i, topic in enumerate(top_picks, 1):
            t_id = topic.get("id")
            t_title = topic.get("title", f"Topic {i}")
            short_title = (t_title[:26] + "...") if len(t_title) > 28 else t_title
            if t_id:
                keyboard_buttons.append([
                    {"text": f"✍️ Write #{i}: {short_title}", "callback_data": f"synth_topic:{t_id}"}
                ])
            else:
                keyboard_buttons.append([
                    {"text": f"✍️ Write #{i}", "callback_data": f"synth_title:{t_title[:40]}"}
                ])

        lines.append("👇 <i>Tap a button below to have AI write the article:</i>")
        message = "\n".join(lines)
        reply_markup = {"inline_keyboard": keyboard_buttons} if keyboard_buttons else None
        res = await self.send_message(message, parse_mode="HTML", reply_markup=reply_markup, chat_id=chat_id)
        return bool(res)

    async def notify_article_drafted(
        self,
        article: Dict[str, Any],
        chat_id: Optional[str] = None,
    ) -> bool:
        """
        Format and send an interactive Editorial Review Card when an AI draft is created.
        Includes inline buttons to [ ✅ Approve & Publish ] or [ ❌ Reject / Archive ].
        """
        if not self.notify_on_draft or not article:
            return False

        article_id = article.get("id")
        title = html.escape(article.get("title", "Untitled Draft"))
        excerpt = html.escape(article.get("excerpt") or "")
        category = html.escape(article.get("category_name") or (article.get("category", {}).get("name") if isinstance(article.get("category"), dict) else None) or "General")
        reading_time = article.get("reading_time_minutes", 3)
        slug = article.get("slug") or ""
        hero_image_url = article.get("hero_image_url")

        frontend_url = settings.FRONTEND_URL.rstrip("/")
        if "://localhost" in frontend_url:
            frontend_url = frontend_url.replace("://localhost", "://127.0.0.1")

        is_published = article.get("status") == "PUBLISHED"
        if is_published and slug:
            preview_url = f"{frontend_url}/blog/{slug}"
            preview_label = "🌐 View Live Article"
        elif article_id:
            preview_url = f"{frontend_url}/admin/articles/{article_id}/edit"
            preview_label = "✏️ Admin Preview"
        else:
            preview_url = f"{frontend_url}/admin/articles"
            preview_label = "✏️ Admin Articles"

        lines = [
            "📰 <b>EDITORIAL REVIEW REQUIRED</b>",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━",
            f"📝 <b>Title:</b> <b>{title}</b>",
            f"📂 <b>Category:</b> <code>{category}</code> | ⏱️ <code>{reading_time} min read</code>",
        ]

        tags = article.get("suggested_tags") or article.get("tags") or []
        if tags:
            tag_names = [t.get("name") if isinstance(t, dict) else str(t) for t in tags[:5]]
            tag_str = " ".join([f"#{t.replace(' ', '')}" for t in tag_names])
            lines.append(f"🏷️ <b>Tags:</b> <code>{html.escape(tag_str)}</code>")

        lines.append("")
        if excerpt:
            lines.append(f"<blockquote>{excerpt}</blockquote>")
            lines.append("")

        lines.extend([
            "🔒 <b>Current Status:</b> <code>AI_DRAFT</code> (Unpublished)",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━",
            "👇 <i>Tap an action below to review & publish:</i>",
        ])

        caption_or_text = "\n".join(lines)

        reply_markup = {
            "inline_keyboard": [
                [
                    {"text": "✅ Approve & Publish", "callback_data": f"publish:{article_id}"}
                ],
                [
                    {"text": preview_label, "url": preview_url},
                    {"text": "❌ Reject / Archive", "callback_data": f"archive:{article_id}"}
                ]
            ]
        }

        # Send with photo if hero image exists
        if hero_image_url:
            res = await self.send_photo(
                photo=hero_image_url,
                caption=caption_or_text,
                parse_mode="HTML",
                reply_markup=reply_markup,
                chat_id=chat_id,
            )
            if res:
                return True

        # Fallback / Default text message
        res = await self.send_message(
            text=caption_or_text,
            parse_mode="HTML",
            reply_markup=reply_markup,
            chat_id=chat_id,
        )
        return bool(res)


notification_service = NotificationService()
