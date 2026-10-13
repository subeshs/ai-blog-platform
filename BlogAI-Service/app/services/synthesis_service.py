import logging
from typing import Dict, Any, List, Optional
from app.client.blog_client import blog_client
from app.services.scraper_service import scraper_service
from app.providers.universal_provider import universal_provider

logger = logging.getLogger("blog_ai_service.synthesis_service")


class SynthesisService:
    """
    Orchestrates the multi-stage synthesis pipeline:
    1. Parallel reference scraping (httpx + BS4)
    2. Fact extraction & verification (Tier 1 model)
    3. Technical essay synthesis (Tier 2 model)
    4. Category matching and BlogApp persistence as AI_DRAFT
    """

    def __init__(self):
        self.scraper = scraper_service
        self.provider = universal_provider
        self.blog_client = blog_client

    async def run_pipeline(
        self,
        topic_title: str,
        reference_urls: List[str],
        tone_preset: str = "DEEP_DIVE",
        category_name: Optional[str] = None,
        event_callback=None,
        auto_save: bool = False,
        telegram_chat_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Execute full pipeline with optional event callback for SSE streaming updates.
        """
        # 1. Scrape reference sources
        if event_callback:
            await event_callback("scraping", {"message": f"Scraping {len(reference_urls)} reference sources..."})

        scraped_docs = await self.scraper.scrape_multiple(reference_urls)
        reference_texts = [doc["content"] for doc in scraped_docs if doc.get("content")]

        # If no reference content could be scraped, use the topic title itself as context
        if not reference_texts:
            reference_texts = [f"Topic Overview: {topic_title}"]

        # 2. Extract facts via Tier 1
        if event_callback:
            await event_callback("extracting", {"message": "Extracting verified facts and metrics (Tier 1)..."})

        extracted_facts = await self.provider.extract_facts(reference_texts, topic_title)

        # 3. Synthesize Markdown via Tier 2
        if event_callback:
            await event_callback("synthesizing", {"message": f"Synthesizing Markdown in '{tone_preset}' tone (Tier 2)..."})

        synthesis_result = await self.provider.synthesize_markdown(
            topic_title=topic_title,
            extracted_facts=extracted_facts,
            tone_preset=tone_preset,
            references=scraped_docs,
        )

        # 4. Match Category in BlogApp
        category_id = None
        try:
            existing_categories = await self.blog_client.get_categories()
            target_cat = (category_name or "Technology").strip().lower()
            for cat in existing_categories:
                if cat.get("name", "").lower() == target_cat or cat.get("slug", "").lower() == target_cat:
                    category_id = cat.get("id")
                    break
            if not category_id and existing_categories:
                # Default to first available category
                category_id = existing_categories[0].get("id")
        except Exception as exc:
            logger.warning("Could not match category: %s", exc)

        # 5. Format sources for BlogApp schema
        sources_payload = []
        for doc in scraped_docs:
            if doc.get("url"):
                sources_payload.append({
                    "title": doc.get("title") or "Reference Source",
                    "publisher": doc.get("publisher") or "External Publication",
                    "url": doc.get("url"),
                })

        # 6. Hero image starts empty so external scraped thumbnails are not used.
        # Hero image is populated exclusively via on-demand AI generation.
        hero_image_url = None

        suggested_tags = synthesis_result.get("suggested_tags", [])

        # 7. Build Article payload
        article_payload = {
            "title": synthesis_result.get("title") or topic_title,
            "excerpt": synthesis_result.get("excerpt"),
            "content_markdown": synthesis_result.get("content_markdown"),
            "suggested_tags": suggested_tags,
            "tag_names": suggested_tags,
            "hero_image_url": hero_image_url,
            "hero_image_prompt": synthesis_result.get("hero_image_prompt"),
            "seo_title": synthesis_result.get("seo_title"),
            "seo_description": synthesis_result.get("seo_description"),
            "category_id": category_id,
            "category_name": category_name or "General",
            "sources": sources_payload,
            "status": "AI_DRAFT",
        }

        # 8. Preview or Auto-Save
        if not auto_save:
            if event_callback:
                await event_callback("preview", {
                    "message": "AI Draft generated successfully. Ready for preview and review.",
                    "draft": article_payload,
                })
            return article_payload

        # If auto_save is True, save directly to BlogApp
        if event_callback:
            await event_callback("saving", {"message": "Submitting article to BlogApp with status='AI_DRAFT'..."})

        created_article = await self.blog_client.create_article(article_payload)

        # Dispatch Telegram Editorial Review card
        try:
            from app.services.notification_service import notification_service
            await notification_service.notify_article_drafted(created_article, chat_id=telegram_chat_id)
        except Exception as n_err:
            logger.warning("Could not dispatch Telegram review notification: %s", n_err)

        if event_callback:
            await event_callback("completed", {
                "message": "AI Draft successfully generated and saved!",
                "article_id": created_article.get("id"),
                "slug": created_article.get("slug"),
                "title": created_article.get("title"),
                "status": "AI_DRAFT",
            })

        return created_article


synthesis_service = SynthesisService()
