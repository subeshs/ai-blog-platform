import asyncio
import logging
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
import httpx

logger = logging.getLogger("blog_ai_service.feed_service")


class FeedService:
    """
    Generalized, multi-domain ingestion engine capable of tracking any keyword or topic:
    - Google News RSS (supports any keyword: politics, tech, finance, science, world news, etc.)
    - Hacker News Algolia Search API
    - arXiv API (for academic/technical subjects)
    - Frontier Tech RSS Feeds
    """

    FRONTIER_RSS_FEEDS = [
        ("Google DeepMind", "https://deepmind.google/blog/rss.xml"),
        ("OpenAI Blog", "https://openai.com/news/rss.xml"),
        ("MIT Tech Review", "https://www.technologyreview.com/feed/"),
    ]

    def __init__(self, timeout: float = 8.0):
        self.timeout = timeout
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        }
        self.limits = httpx.Limits(max_keepalive_connections=20, max_connections=50)
        self._client: Optional[httpx.AsyncClient] = None

    def get_client(self) -> httpx.AsyncClient:
        """Get or initialize the shared pooled AsyncClient."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=self.timeout,
                headers=self.headers,
                limits=self.limits,
                follow_redirects=True,
            )
        return self._client

    async def close(self):
        """Close the persistent client pool cleanly."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def fetch_google_news(self, query: Optional[str] = None) -> List[Dict[str, Any]]:
        """Fetch trending stories from Google News RSS for any keyword or top stories."""
        if query and query.strip().lower() not in ("trending", "all", ""):
            encoded_query = urllib.parse.quote(query.strip())
            url = f"https://news.google.com/rss/search?q={encoded_query}&hl=en-US&gl=US&ceid=US:en"
        else:
            url = "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en"

        results = []
        try:
            client = self.get_client()
            res = await client.get(url)
            if res.status_code == 200:
                root = ET.fromstring(res.text)
                for item in root.findall(".//item")[:15]:
                    title = item.findtext("title", "").strip()
                    link = item.findtext("link", "").strip()
                    pub_date = item.findtext("pubDate", "")
                    desc = item.findtext("description", "").strip()
                    
                    # Strip HTML tags from description if present
                    if "<" in desc and ">" in desc:
                        import re
                        desc = re.sub(r"<[^>]+>", " ", desc).strip()

                    if title and link:
                        results.append({
                            "title": title,
                            "summary": desc[:300] if desc else title,
                            "source": "Google News",
                            "source_url": link,
                            "published_at": pub_date or datetime.now(timezone.utc).isoformat(),
                        })
        except Exception as exc:
            logger.warning("Google News feed fetch failed: %s", exc)

        return results

    async def fetch_hacker_news(self, query: Optional[str] = None) -> List[Dict[str, Any]]:
        """Fetch trending discussions from Hacker News Algolia Search API."""
        if query and query.strip().lower() not in ("trending", "all", ""):
            encoded = urllib.parse.quote(query.strip())
            url = f"https://hn.algolia.com/api/v1/search?query={encoded}&tags=story&hitsPerPage=15"
        else:
            url = "https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=15"

        results = []
        try:
            client = self.get_client()
            res = await client.get(url)
            if res.status_code == 200:
                data = res.json()
                for hit in data.get("hits", [])[:15]:
                    title = hit.get("title") or hit.get("story_title")
                    url_link = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
                    points = hit.get("points") or 0
                    
                    if title and url_link:
                        results.append({
                            "title": title.strip(),
                            "summary": f"Hacker News discussion ({points} points, {hit.get('num_comments', 0)} comments).",
                            "source": "Hacker News",
                            "source_url": url_link,
                            "published_at": hit.get("created_at") or datetime.now(timezone.utc).isoformat(),
                        })
        except Exception as exc:
            logger.warning("Hacker News fetch failed: %s", exc)

        return results

    async def fetch_arxiv(self, query: Optional[str] = None) -> List[Dict[str, Any]]:
        """Fetch recent research papers from arXiv Atom API."""
        q = query.strip() if query and query.strip().lower() not in ("trending", "all", "") else "artificial intelligence OR machine learning"
        encoded = urllib.parse.quote(f"all:{q}")
        url = f"http://export.arxiv.org/api/query?search_query={encoded}&start=0&max_results=8&sortBy=submittedDate&sortOrder=descending"

        results = []
        try:
            client = self.get_client()
            res = await client.get(url)
            if res.status_code == 200:
                root = ET.fromstring(res.text)
                ns = {"atom": "http://www.w3.org/2005/Atom"}
                for entry in root.findall("atom:entry", ns):
                    title = entry.findtext("atom:title", "", ns).replace("\n", " ").strip()
                    summary = entry.findtext("atom:summary", "", ns).replace("\n", " ").strip()
                    link = entry.findtext("atom:id", "", ns).strip()
                    published = entry.findtext("atom:published", "", ns).strip()

                    if title and link:
                        results.append({
                            "title": title,
                            "summary": summary[:350] + "..." if len(summary) > 350 else summary,
                            "source": "arXiv",
                            "source_url": link,
                            "published_at": published or datetime.now(timezone.utc).isoformat(),
                        })
        except Exception as exc:
            logger.warning("arXiv fetch failed: %s", exc)

        return results

    async def fetch_rss_feed(self, source_name: str, feed_url: str) -> List[Dict[str, Any]]:
        """Fetch stories from an individual RSS/Atom feed."""
        results = []
        try:
            client = self.get_client()
            res = await client.get(feed_url)
            if res.status_code == 200:
                root = ET.fromstring(res.text)
                items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
                for item in items[:8]:
                    title = item.findtext("title") or item.findtext("{http://www.w3.org/2005/Atom}title") or ""
                    link = item.findtext("link") or ""
                    if not link:
                        link_elem = item.find("{http://www.w3.org/2005/Atom}link")
                        if link_elem is not None:
                            link = link_elem.attrib.get("href", "")

                    desc = item.findtext("description") or item.findtext("{http://www.w3.org/2005/Atom}summary") or ""
                    if "<" in desc and ">" in desc:
                        import re
                        desc = re.sub(r"<[^>]+>", " ", desc).strip()

                    if title.strip() and link.strip():
                        results.append({
                            "title": title.strip(),
                            "summary": desc[:300].strip() if desc else title.strip(),
                            "source": source_name,
                            "source_url": link.strip(),
                            "published_at": datetime.now(timezone.utc).isoformat(),
                        })
        except Exception as exc:
            logger.warning("RSS fetch failed for %s (%s): %s", source_name, feed_url, exc)

        return results

    async def aggregate_all(self, query: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Concurrently query Google News, Hacker News, arXiv, and Frontier RSS feeds
        using asyncio.gather for ultra-fast parallel aggregation.
        """
        task_names = ["Google News", "Hacker News", "arXiv"] + [name for name, _ in self.FRONTIER_RSS_FEEDS]

        tasks = [
            self.fetch_google_news(query),
            self.fetch_hacker_news(query),
            self.fetch_arxiv(query),
        ]
        for name, url in self.FRONTIER_RSS_FEEDS:
            tasks.append(self.fetch_rss_feed(name, url))

        results_lists = await asyncio.gather(*tasks, return_exceptions=True)
        aggregated = []
        for name, res in zip(task_names, results_lists):
            if isinstance(res, Exception):
                logger.warning("[Feed Task: %s] Error fetching feed: %s", name, res)
            elif isinstance(res, list):
                sample_titles = [f"'{item.get('title', '')[:50]}...'" for item in res[:2]]
                sample_str = f" | Samples: {', '.join(sample_titles)}" if sample_titles else ""
                logger.info("[Feed Task: %s] Successfully fetched %d items%s", name, len(res), sample_str)
                aggregated.extend(res)
            else:
                logger.warning("[Feed Task: %s] Unexpected result type: %s", name, type(res))

        logger.info("Aggregated %d raw candidate topics for query '%s'", len(aggregated), query or "trending")
        return aggregated


feed_service = FeedService()
