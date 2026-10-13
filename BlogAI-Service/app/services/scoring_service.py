import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional
from difflib import SequenceMatcher
from sqlalchemy.orm import Session

from app.models.topic import CachedTopic
from app.config import settings

logger = logging.getLogger("blog_ai_service.scoring_service")


class ScoringService:
    """
    Ranks candidate topics on a 0–100 scale, deduplicates against existing articles,
    and maintains the SQLite cache in agent.db.
    """

    def calculate_score(self, item: Dict[str, Any], query: Optional[str] = None) -> int:
        """
        Calculate a composite 0–100 score based on:
        - Source authority & reputation
        - Title substance & depth
        - Query relevance
        """
        score = 60  # Base score

        source = item.get("source", "").lower()
        if "arxiv" in source:
            score += 18  # High authority research
        elif "deepmind" in source or "openai" in source or "mit" in source:
            score += 20  # Primary frontier source
        elif "hacker news" in source:
            score += 7  # Community interest
        elif "google news" in source:
            score += 15  # Broad journalistic coverage

        title = item.get("title", "")
        summary = item.get("summary", "")

        # Reward substantive length and structure
        if len(title.split()) >= 6:
            score += 5
        if len(summary.split()) >= 20:
            score += 5

        # Query relevance bonus
        if query and query.lower() not in ("trending", "all", ""):
            query_terms = [t for t in query.lower().split() if len(t) > 2]
            title_lower = title.lower()
            matching_terms = sum(1 for term in query_terms if term in title_lower)
            if query_terms:
                score += min(15, int((matching_terms / len(query_terms)) * 15))

        return min(100, max(45, score))

    def deduplicate(
        self,
        candidates: List[Dict[str, Any]],
        existing_articles: List[Dict[str, Any]],
        similarity_threshold: float = 0.70,
    ) -> List[Dict[str, Any]]:
        """
        Deduplicate candidates against existing articles and within the candidate set.
        """
        existing_titles = [a.get("title", "").lower() for a in existing_articles if a.get("title")]
        
        unique_candidates: List[Dict[str, Any]] = []
        seen_titles: List[str] = []

        for item in candidates:
            title = item.get("title", "").strip()
            if not title or len(title) < 5:
                continue

            title_lower = title.lower()

            # Check duplicate against existing published/draft articles
            is_existing_dup = any(
                SequenceMatcher(None, title_lower, ext).ratio() >= similarity_threshold
                for ext in existing_titles
            )
            if is_existing_dup:
                continue

            # Check duplicate within current candidate batch
            is_batch_dup = any(
                SequenceMatcher(None, title_lower, seen).ratio() >= similarity_threshold
                for seen in seen_titles
            )
            if is_batch_dup:
                continue

            seen_titles.append(title_lower)
            unique_candidates.append(item)

        return unique_candidates

    def rank_and_cache(
        self,
        raw_items: List[Dict[str, Any]],
        existing_articles: List[Dict[str, Any]],
        query: Optional[str],
        db: Session,
        limit: int = 10,
    ) -> List[CachedTopic]:
        """Score, deduplicate, and persist top topics into agent.db."""
        query_key = (query or "trending").strip().lower()
        
        # Deduplicate
        unique_items = self.deduplicate(raw_items, existing_articles)

        # Score items
        scored_items = []
        for item in unique_items:
            score = self.calculate_score(item, query=query)
            scored_items.append({
                **item,
                "score": score,
                "category_suggestion": self._suggest_category(item),
            })

        # Sort descending by score
        scored_items.sort(key=lambda x: x["score"], reverse=True)
        top_items = scored_items[:limit]

        # Purge existing cached topics for this query key
        db.query(CachedTopic).filter(CachedTopic.query_keyword == query_key).delete()

        # Automatic Housekeeping: purge stale cached topics older than 24 hours
        stale_cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        db.query(CachedTopic).filter(CachedTopic.cached_at < stale_cutoff).delete()

        # Insert new cached topics
        now = datetime.now(timezone.utc)
        saved_topics = []
        for item in top_items:
            topic = CachedTopic(
                query_keyword=query_key,
                title=item["title"],
                summary=item["summary"],
                source=item["source"],
                source_url=item["source_url"],
                score=item["score"],
                category_suggestion=item["category_suggestion"],
                discovered_at=now,
                cached_at=now,
            )
            db.add(topic)
            saved_topics.append(topic)

        db.commit()
        for t in saved_topics:
            db.refresh(t)

        logger.info("Persisted %d cached topics for query '%s'", len(saved_topics), query_key)
        return saved_topics

    def get_cached_topics(
        self,
        query: Optional[Any],
        db: Session,
        limit: int = 10,
    ) -> List[CachedTopic]:
        """Retrieve cached topics for query/keywords if fresh (< 6h TTL). If query is omitted or 'trending', returns top-ranked topics across all keywords."""
        ttl_cutoff = datetime.now(timezone.utc) - timedelta(hours=settings.CACHE_TTL_HOURS)

        query_filter = [CachedTopic.cached_at >= ttl_cutoff]
        if query:
            if isinstance(query, list):
                kw_lowers = [k.strip().lower() for k in query if k and k.strip().lower() not in ("trending", "all", "")]
                if kw_lowers:
                    query_filter.append(CachedTopic.query_keyword.in_(kw_lowers))
            elif isinstance(query, str) and query.strip().lower() not in ("trending", "all", ""):
                query_filter.append(CachedTopic.query_keyword == query.strip().lower())

        cached = (
            db.query(CachedTopic)
            .filter(*query_filter)
            .order_by(CachedTopic.score.desc(), CachedTopic.discovered_at.desc())
            .limit(limit)
            .all()
        )
        return cached

    def _suggest_category(self, item: Dict[str, Any]) -> str:
        """Infer category based on keywords in title and summary."""
        text = (item.get("title", "") + " " + item.get("summary", "")).lower()
        if any(w in text for w in ["politic", "election", "senate", "government", "policy", "diplomacy"]):
            return "Politics"
        if any(w in text for w in ["finance", "economy", "market", "stock", "inflation", "crypto", "banking"]):
            return "Finance"
        if any(w in text for w in ["climate", "energy", "solar", "carbon", "environment"]):
            return "Climate & Energy"
        if any(w in text for w in ["health", "biotech", "medicine", "pharma", "biology"]):
            return "Health & Biotech"
        if any(w in text for w in ["ai", "model", "neural", "deep learning", "llm", "quantum", "software", "code"]):
            return "Technology"
        return "General"


scoring_service = ScoringService()
