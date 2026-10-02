import asyncio
import logging
import re
from typing import Dict, Any, List, Optional
import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger("blog_ai_service.scraper_service")


class ScraperService:
    """
    Parallel asynchronous web scraper that cleans web pages,
    strips ads/boilerplate, and caps text density to avoid LLM context bloat.
    """

    def __init__(self, timeout: float = 12.0, max_words: int = 3000):
        self.timeout = timeout
        self.max_words = max_words
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }

    async def scrape_url(self, url: str) -> Dict[str, Any]:
        """Scrape a single URL, clean text, and extract metadata."""
        # Handle special case: arXiv abstract URL
        clean_url = url
        if "arxiv.org/pdf/" in clean_url:
            clean_url = clean_url.replace("/pdf/", "/abs/").replace(".pdf", "")

        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=self.headers, follow_redirects=True) as client:
                res = await client.get(clean_url)
                if res.status_code != 200:
                    logger.warning("Failed to fetch %s (status %d)", clean_url, res.status_code)
                    return {
                        "url": clean_url,
                        "title": "",
                        "content": "",
                        "publisher": "",
                        "success": False,
                    }

                soup = BeautifulSoup(res.text, "html.parser")

                # Remove noise elements
                for element in soup(["script", "style", "nav", "footer", "header", "aside", "form", "noscript", "svg", "iframe", "button"]):
                    element.decompose()

                # Extract page title
                title = ""
                if soup.title and soup.title.string:
                    title = soup.title.string.strip()
                elif soup.find("h1"):
                    title = soup.find("h1").get_text().strip()

                # Find main article content container if available
                article_container = (
                    soup.find("article")
                    or soup.find("main")
                    or soup.find(class_=re.compile(r"article|content|post|entry|paper", re.I))
                    or soup.body
                )

                if not article_container:
                    article_container = soup

                # Extract text
                raw_text = article_container.get_text(separator="\n")
                
                # Clean up whitespace and empty lines
                lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
                clean_text = "\n\n".join(lines)

                # Cap density to avoid LLM context bloat
                words = clean_text.split()
                if len(words) > self.max_words:
                    clean_text = " ".join(words[:self.max_words]) + "\n\n[Content truncated at density cap...]"

                # Publisher estimation from domain
                publisher = self._extract_publisher(clean_url, soup)
                og_image = self._extract_image(soup)

                return {
                    "url": clean_url,
                    "title": title or "Reference Document",
                    "content": clean_text,
                    "publisher": publisher,
                    "og_image": og_image,
                    "word_count": len(words),
                    "success": True,
                }

        except Exception as exc:
            logger.warning("Scraping error for %s: %s", clean_url, exc)
            return {
                "url": clean_url,
                "title": "",
                "content": f"[Could not scrape content from {clean_url}: {exc}]",
                "publisher": "",
                "og_image": None,
                "success": False,
            }

    async def scrape_multiple(self, urls: List[str]) -> List[Dict[str, Any]]:
        """Scrape multiple reference URLs in parallel via asyncio.gather."""
        tasks = [self.scrape_url(url) for url in urls if url]
        results = await asyncio.gather(*tasks, return_exceptions=False)
        return results

    def _extract_image(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract OpenGraph or Twitter preview image URL if available."""
        og_img = soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "twitter:image"})
        if og_img and og_img.get("content"):
            img_url = og_img["content"].strip()
            if img_url.startswith("http://") or img_url.startswith("https://"):
                return img_url
        return None

    def _extract_publisher(self, url: str, soup: BeautifulSoup) -> str:
        """Infer publisher name from metadata or hostname."""
        # Check meta tags
        meta_site = soup.find("meta", property="og:site_name")
        if meta_site and meta_site.get("content"):
            return meta_site["content"].strip()

        # Fallback to domain name
        try:
            from urllib.parse import urlparse
            netloc = urlparse(url).netloc
            parts = netloc.replace("www.", "").split(".")
            if parts:
                return parts[0].capitalize()
        except Exception:
            pass
        return "Frontier Media"


scraper_service = ScraperService()
