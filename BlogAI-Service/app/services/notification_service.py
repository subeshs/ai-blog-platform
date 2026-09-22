import logging
from typing import List, Dict, Any, Optional
import httpx
from app.config import settings

logger = logging.getLogger("blog_ai_service.notification_service")


class NotificationService:
    """
    Asynchronous notification dispatcher supporting Telegram Bot API
    and webhook alerts. Gracefully falls back to logging if not configured.
    """

    def __init__(self):
        self.bot_token = settings.TELEGRAM_BOT_TOKEN
        self.chat_id = settings.TELEGRAM_CHAT_ID
        self.notify_on_discovery = settings.NOTIFY_ON_DISCOVERY
        self.notify_on_draft = settings.NOTIFY_ON_DRAFT

    @property
    def is_telegram_configured(self) -> bool:
        return bool(self.bot_token and self.chat_id)

    async def send_message(self, text: str, parse_mode: str = "Markdown") -> bool:
        """Send a formatted text message to the configured Telegram chat."""
        if not self.is_telegram_configured:
            logger.debug("Telegram not configured, skipping notification: %s", text[:80])
            return False

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": False,
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(url, json=payload)
                if res.is_success:
                    logger.info("Successfully sent Telegram notification to %s", self.chat_id)
                    return True
                else:
                    logger.warning(
                        "Telegram API error (%d): %s", res.status_code, res.text
                    )
                    return False
        except Exception as exc:
            logger.warning("Failed to send Telegram message: %s", exc)
            return False

    async def notify_topics_discovered(
        self,
        keyword: str,
        topics: List[Dict[str, Any]],
        min_score: int = 75,
    ) -> bool:
        """Format and send top discovered topics to Telegram."""
        if not self.notify_on_discovery or not topics:
            return False

        # Filter top-tier topics
        top_picks = [t for t in topics if t.get("score", 0) >= min_score][:3]
        if not top_picks:
            top_picks = topics[:2]

        lines = [
            f"🚨 *Top Trending Topics Discovered*",
            f"🔍 *Keyword:* `{keyword}`",
            "",
        ]

        for i, topic in enumerate(top_picks, 1):
            title = topic.get("title", "").replace("*", "\\*")
            score = topic.get("score", 0)
            source = topic.get("source", "Web")
            url = topic.get("source_url", "")
            lines.append(f"{i}. *{title}*")
            lines.append(f"   🏆 *Score:* `{score}/100` | 📰 *Source:* `{source}`")
            if url:
                lines.append(f"   🔗 [Read Reference Source]({url})")
            lines.append("")

        lines.append("👉 _Review and synthesize in the AI Studio._")
        message = "\n".join(lines)
        return await self.send_message(message)

    async def notify_article_drafted(self, article: Dict[str, Any]) -> bool:
        """Format and send an alert when a new AI draft article is synthesized."""
        if not self.notify_on_draft or not article:
            return False

        title = article.get("title", "Untitled Draft").replace("*", "\\*")
        excerpt = article.get("excerpt", "").replace("*", "\\*")
        category = article.get("category_name") or "General"
        reading_time = article.get("reading_time_minutes", 3)

        lines = [
            f"✨ *New AI Draft Synthesized*",
            f"📝 *Title:* *{title}*",
            f"📂 *Category:* `{category}` | ⏱️ `{reading_time} min read`",
            "",
        ]
        if excerpt:
            lines.append(f"> _{excerpt}_")
            lines.append("")

        lines.append(f"🔒 *Status:* `AI_DRAFT` (Awaiting Editorial Approval)")
        lines.append("👉 _Open Admin Articles to review and publish._")

        message = "\n".join(lines)
        return await self.send_message(message)


notification_service = NotificationService()
