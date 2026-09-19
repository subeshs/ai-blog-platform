# Implementation Plan: Modular AI Content Automation System (Phase 2 - Version 2)

> **Document Status**: Current Working Plan (Version 2)  
> **Approach**: Standalone Modular AI Content Service (`BlogAI-Agent`) + CLI-First Workflow + Multi-Source Ingestion (arXiv, Hacker News, Frontier Blogs) + 10-Topic Discovery & Custom Input + BeautifulSoup/httpx Scraping + BlogApp REST API Integration. (Telegram Bot deferred to Phase 3).

---

## 1. System Architecture (Version 2)

```mermaid
graph TD
    subgraph S1["Phase 2: Standalone AI Content System - CLI-First"]
        A1["arXiv API: cs.AI & cs.LG"] -->|"Ingest Feeds"| B["Topic Discovery Job (jobs.discover_topics)"]
        A2["Hacker News API: Score > 100"] -->|"Ingest Top Stories"| B
        A3["Frontier Blogs: DeepMind, OpenAI, Anthropic"] -->|"Ingest RSS"| B
        B -->|"AIProvider & Scoring Algorithm (0-100)"| C["10 Scored Topic Suggestions"]
        U["User Selection: Pick from 10 or Input Custom Topic"] -->|"Select Topic"| D["Selected Topic"]
        D -->|"jobs.research_topic"| E["Research Agent (BeautifulSoup + httpx)"]
        E -->|"Store Facts in Research Table"| F["Research Findings and Sources"]
        F -->|"jobs.generate_article"| G["Article Generation"]
        G -->|"Structured Markdown and Citations"| H["Save as AI_DRAFT via BlogApp API"]
    end

    subgraph S2["BlogApp Platform - Core"]
        H -->|"POST /api/admin/articles - Status: AI_DRAFT"| I[("Database: SQLite / PostgreSQL")]
        I --> J["Editorial Admin Panel: /admin/articles"]
        J -->|"Human Review and Approval"| K{"Human Decision"}
        K -->|"Approve and Publish"| L["Status: PUBLISHED"]
        K -->|"Edit in Composer"| M["Revise Markdown"]
        K -->|"Discard"| N["Status: ARCHIVED"]
    end

    subgraph S3["Phase 3: Telegram Bot - Deferred"]
        P["Telegram Bot Notifications and 1-Click Approvals"]
    end
```

---

## 2. Multi-Source Ingestion & Topic Discovery Pipeline

The discovery engine (`jobs/discover_topics.py`) automatically discovers, filters, and ranks stories from three primary streams:

### A. Ingestion Sources
1. **arXiv API (`cs.AI` & `cs.LG`)**:
   - Queries recent preprints in Artificial Intelligence and Machine Learning.
   - Extracts paper title, abstract, authors, and direct PDF/abs links.
2. **Hacker News API (`firebaseio.com/v0`)**:
   - Ingests `topstories` and `beststories`.
   - Filters strictly for items with **`score > 100`** and technical relevance to eliminate off-topic submissions.
3. **Frontier Tech Blogs & Research RSS**:
   - **DeepMind Research**: `deepmind.google/blog/rss.xml`
   - **OpenAI Research / News**: `openai.com/news/rss.xml`
   - **Anthropic Research**: RSS/Atom feed of latest safety and architectural announcements.

### B. Scoring Algorithm (0–100 Points)
Every candidate story is evaluated across three weighted dimensions:
- **Category Alignment (0–40 pts)**: Relevance to BlogApp's 4 core categories (*Artificial Intelligence*, *Systems Architecture*, *Cognitive Science*, *Future of Computing*).
- **Technical Depth & Novelty (0–40 pts)**: Prefers papers, architectural breakthroughs, and technical benchmarks over commercial press releases.
- **Deduplication against BlogApp Dispatches (0–20 pts)**:
  - Fetches existing published/draft articles from `BlogApp` API (`GET /api/articles?limit=100`).
  - Calculates title/semantic similarity to prevent redundant coverage.
  - Stories with high duplication are penalized or eliminated.

The top **10 highest-scoring topics** are presented in the interactive CLI for editorial selection.

---

## 3. Content Extraction & Web Scraping Engine

The research workflow uses an async scraper built on **`httpx`** and **`BeautifulSoup` (BS4)**:

- **Async HTTP Client (`httpx.AsyncClient`)**:
  - Realistic User-Agent rotation and polite rate limiting.
  - Timeout and retry handling with exponential backoff.
- **Clean Content Extraction (`BeautifulSoup`)**:
  - Strips clutter: `<script>`, `<style>`, `<nav>`, `<footer>`, header banners, cookie notices, and advertisements.
  - Extracts clean article body text, subheadings, code snippets, and blockquotes.
  - Extracts publication metadata: publication date, author, publisher name, canonical URL, and primary citations.
- **arXiv Extraction**:
  - Parses paper abstracts, sections, and bibliographic references directly from arXiv HTML/abstract pages.

---

## 4. Database Models (Inside `BlogAI-Agent`)

`BlogAI-Agent` maintains its own persistent SQLite/PostgreSQL database for tracking discovered topics, research findings, and generation runs:

### A. `Topic`
Tracks candidate topic suggestions, user selection, and lifecycle:
- `id`: Integer PK, autoincrement
- `title`: String(255), not null
- `summary`: Text, not null
- `category`: String(100), not null (maps to BlogApp categories)
- `source_urls`: JSON / Text (list of URLs that triggered this topic)
- `source_data`: JSON / Text (raw metadata from search/RSS)
- `score`: Float (relevance & editorial depth score 0.0 - 100.0)
- `status`: Enum (`GENERATED`, `SELECTED`, `REJECTED`, `USED`), default `GENERATED`
- `generated_at`: DateTime(timezone=True), default now
- `selected_at`: DateTime(timezone=True), nullable

### B. `Research`
Stores raw extracted content, factual data, and source references:
- `id`: Integer PK, autoincrement
- `topic_id`: Integer, ForeignKey(`topics.id`), indexed
- `source_url`: String(1024), not null
- `source_title`: String(255), not null
- `source_content`: Text, not null (clean readable text extracted from page)
- `extracted_facts`: JSON / Text (bulleted facts, key statistics, claims)
- `created_at`: DateTime(timezone=True), default now

### C. `GenerationJob`
Audits every AI generation run with timing and provider telemetry:
- `id`: Integer PK, autoincrement
- `topic_id`: Integer, ForeignKey(`topics.id`), indexed
- `status`: Enum (`PENDING`, `RUNNING`, `COMPLETED`, `FAILED`), default `PENDING`
- `prompt_version`: String(50), not null (e.g., `v1.2-editorial`)
- `provider`: String(50), not null (e.g., `gemini`, `openai`, `claude`)
- `model`: String(100), not null (e.g., `gemini-1.5-pro`, `gpt-4o`)
- `started_at`: DateTime(timezone=True), default now
- `completed_at`: DateTime(timezone=True), nullable
- `error_message`: Text, nullable

---

## 5. BlogApp Platform Updates

To support the new workflow without breaking existing behavior:
1. **Update `ArticleStatus` Enum** (`backend/app/models/article.py`):
   - Add `AI_DRAFT = "AI_DRAFT"` alongside `DRAFT`, `PUBLISHED`, `ARCHIVED`.
   - The AI agent will submit articles with `status: "AI_DRAFT"`.
2. **Update Frontend Types & Filters** (`frontend/src/types/index.ts` & `frontend/src/app/admin/articles/page.tsx`):
   - Add `'AI_DRAFT'` to `ArticleStatus` type and add an **"AI Drafts"** filter pill in the admin articles table.
3. **Zero Auto-Publish Rule**:
   - The AI agent will **never** set `status: "PUBLISHED"`.
   - Human approval via the admin dashboard is strictly required to transition `AI_DRAFT` $\rightarrow$ `PUBLISHED`.

---

## 6. Modular Provider Abstractions

### A. `AIProvider` Interface
Abstract base class defining the provider-independent contract:

```python
from abc import ABC, abstractmethod
from typing import List, Dict, Any

class AIProvider(ABC):
    @abstractmethod
    async def generate_topics(
        self, candidate_stories: List[Dict[str, Any]], categories: List[str]
    ) -> List[Dict[str, Any]]:
        """Generate 10 scored topic suggestions from raw candidate stories."""
        pass

    @abstractmethod
    async def research_topic(
        self, topic_title: str, topic_summary: str, source_contents: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """Extract factual information, identify conflicting claims, and structure research."""
        pass

    @abstractmethod
    async def generate_article(
        self, topic: Dict[str, Any], research: List[Dict[str, Any]], available_categories: List[str]
    ) -> Dict[str, Any]:
        """Synthesize an authoritative, original Markdown article with citations."""
        pass

    @abstractmethod
    async def generate_metadata(
        self, content_markdown: str
    ) -> Dict[str, str]:
        """Generate SEO title, meta description, and hero image generation prompt."""
        pass
```

Implementations:
- **`GeminiProvider`** (`google-generativeai` / `google-genai` SDK)
- **`OpenAIProvider`** (`openai` SDK)
- **`ClaudeProvider`** (`anthropic` SDK)
- **`OllamaProvider`** (Local models via HTTP)

Configured via environment variables:
```env
AI_PROVIDER=gemini        # or openai, claude, ollama
AI_MODEL=gemini-1.5-pro   # or gpt-4o, claude-3-5-sonnet
AI_API_KEY=your_key_here
```

### B. `SearchProvider` & Feed Providers
- **`DuckDuckGoSearchProvider`** / **`TavilySearchProvider`**: Web search for user custom topics and secondary research sources.
- **`ArxivFeedProvider`**: Ingests arXiv `cs.AI` and `cs.LG` feeds.
- **`HackerNewsProvider`**: Ingests Hacker News `topstories` with score filtering (`score > 100`).
- **`FrontierBlogFeedProvider`**: Ingests RSS feeds from DeepMind, OpenAI, and Anthropic.

---

## 7. Article Generation Structure & Styling

The generated article returns a strict structured schema:
- `title`: Compelling, editorial-grade headline.
- `slug`: URL-friendly slug.
- `excerpt`: 2–3 sentence executive summary.
- `content_markdown`: Clean, deep-dive Markdown body with clear section hierarchy, code blocks, and analysis.
- `category`: Matches one of BlogApp's categories (*Artificial Intelligence*, *Systems Architecture*, *Cognitive Science*, *Future of Computing*).
- `tags`: 3–6 relevant topic tags.
- `seo_title`: Under 60 characters.
- `seo_description`: Under 160 characters.
- `hero_image_prompt`: Detailed visual prompt for generating hero photography.
- `sources`: Array of `{title, publisher, url, published_at}`.

---

## 8. Interactive CLI Workflow & Job Abstraction

The system provides standalone job scripts in `jobs/` that can run via cron or interactive CLI:

```
BlogAI-Agent/
├── jobs/
│   ├── discover_topics.py   # Daily discovery & generation of 10 topics
│   ├── research_topic.py    # Deep multi-source research on a selected topic
│   └── generate_article.py  # Article synthesis and submission to BlogApp
```

### CLI Commands:

#### 1. Discover Topics (`python -m jobs.discover_topics`)
- Ingests arXiv (`cs.AI`/`cs.LG`), Hacker News (`score > 100`), and frontier blogs (DeepMind, OpenAI, Anthropic).
- Deduplicates against existing `BlogApp` articles.
- Evaluates relevance and generates **10 scored topic suggestions**.
- Prints an interactive list to the console:
  ```text
  === 10 TOPIC SUGGESTIONS FOR TODAY ===
  [1] [AI] Tree-of-Thought Deliberation in Large Language Models (Score: 94)
  [2] [Systems] eBPF-Based Kernel Tracing in High-Throughput Microservices (Score: 89)
  [3] [Future] Neuromorphic Spiking Architectures for Edge Inference (Score: 86)
  ...
  [10] [Cognitive] Neural Interface Decoding for Motor Synthesis (Score: 78)

  Select topic [1-10], or type 'custom' to input your own topic:
  ```

#### 2. Feed Custom Topic (`python -m jobs.discover_topics --custom "..."`)
- If the user provides a custom topic, the system searches the web for relevant stories matching that topic, formats it, and queues it for research.

#### 3. Run Full Pipeline on Selected Topic
```powershell
# Research and draft topic #1
python -m jobs.research_topic --topic-id 1
python -m jobs.generate_article --topic-id 1

# Or all-in-one execution:
python run.py --interactive
```

---

## 9. Structured Logging

Every job logs to `logs/agent.log` and standard output:
- `job_id`: Unique execution identifier
- `topic_id`: Associated topic ID
- `provider`: Active AI provider (`gemini`, `openai`, etc.)
- `model`: Model name (`gemini-1.5-pro`)
- `start_time` & `end_time`: Execution duration in seconds
- `status`: `PENDING` $\rightarrow$ `RUNNING` $\rightarrow$ `COMPLETED` / `FAILED`
- `errors`: Full trace if failure occurs
- **Security**: Never logs API keys, secret tokens, or user passwords.

---

## 10. Verification Plan

### Automated Tests
- `tests/test_provider_abstraction.py`: Tests that changing `AI_PROVIDER` properly instantiates the provider interface.
- `tests/test_ingestion_sources.py`: Tests arXiv, Hacker News, and RSS parsers with mock payloads.
- `tests/test_scraper.py`: Tests `httpx` + `BeautifulSoup` content cleaner and citation extractor.
- `tests/test_topic_discovery.py`: Tests 0–100 scoring, deduplication against `BlogApp` articles, and generation of 10 structured topics.
- `tests/test_research_agent.py`: Tests fact extraction and multi-source parsing.
- `tests/test_article_generation.py`: Tests structured JSON schema validation and Markdown output.
- `tests/test_blog_api_client.py`: Tests posting an article to `BlogApp` with `status: "AI_DRAFT"`.

### Manual End-to-End Verification
1. Run `python -m jobs.discover_topics` $\rightarrow$ Verify 10 scored topics are displayed from arXiv, HN, and frontier blogs.
2. Select a topic (or input a custom topic).
3. Run research & generation $\rightarrow$ Verify `BeautifulSoup` + `httpx` extracts facts, `GenerationJob` logs completion, and article is generated with Markdown, code blocks, and sources.
4. Open `BlogApp` Admin at [http://localhost:3000/admin/articles](http://localhost:3000/admin/articles) $\rightarrow$ Verify the new draft appears with status `AI_DRAFT`.
5. Review the draft in `BlogApp` and click "Publish" $\rightarrow$ Verify it goes live on the blog.
