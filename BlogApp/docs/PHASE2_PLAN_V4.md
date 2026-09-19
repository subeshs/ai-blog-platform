# Implementation Plan: Optimized In-App AI Content Studio (Phase 2 - Version 4)

> **Document Status**: Current Working Plan (Version 4 - Optimized)  
> **Approach**: In-App `/admin/ai` Web Studio + Sub-100ms Cached Topic Discovery + Parallel Async Scraping (`asyncio.gather`) + Two-Tier Model Routing (Flash/Pro) + Server-Sent Events (SSE) Live Progress + Tone Presets + Zero Auto-Publish (`AI_DRAFT`). (CLI deprecated; Telegram Bot deferred to Phase 3).

---

## 1. System Architecture (Version 4 - Optimized)

```mermaid
graph TD
    subgraph S1["Optimized Multi-Source Ingestion (Parallel asyncio.gather)"]
        A1["arXiv API (cs.AI / cs.LG)"] -->|"Parallel Fetch"| B["Feed Aggregator"]
        A2["Hacker News (Score > 100)"] -->|"Parallel Fetch"| B
        A3["Frontier Blogs (DeepMind, OpenAI, Anthropic)"] -->|"Parallel Fetch"| B
        B -->|"Tier 1 Model: Fast 0-100 Scoring & Deduplication"| C[("Cached AiTopic Table - 6h TTL")]
    end

    subgraph S2["In-App AI Studio: /admin/ai (< 100ms Load)"]
        C --> D["Instant Topic Grid (Scores, Badges, Presets)"]
        U["Custom Topic / arXiv / Blog URL Input"] --> E["On-Demand Synthesis Form"]
        D --> F["Tone Presets: Deep Dive | Executive | Tutorial"]
        E --> F
        F -->|"SSE Stream Request"| G["/api/admin/ai/generate-stream"]
    end

    subgraph S3["Optimized Research & Synthesis Pipeline"]
        G -->|"Concurrently Scrape Sources"| H["Parallel Async Scraper (httpx + BS4)"]
        H -->|"Tier 1 Model: Extract Key Facts"| I["Fact Extraction & Contradiction Check"]
        I -->|"Tier 2 Model: Authoritative Synthesis"| J["Deep Markdown Article Synthesis"]
        J -->|"Save as status: AI_DRAFT"| K[("Database: articles table")]
    end

    subgraph S4["Editorial Review & Publishing"]
        K --> L["SSE 'Completed' Event: Live Preview & One-Click Edit"]
        L --> M["Markdown Composer: /admin/articles/id/edit"]
        M --> N{"Human Editorial Decision"}
        N -->|"Approve & Publish"| O["Status: PUBLISHED"]
        N -->|"Revise"| P["Edit in Composer"]
        N -->|"Discard"| Q["Status: ARCHIVED"]
    end
```

---

## 2. Key Optimizations Introduced in Version 4

| Dimension | Version 3 (Previous) | Version 4 (Optimized) | Impact |
| :--- | :--- | :--- | :--- |
| **Page Load Latency** | 5–8 seconds (fetches feeds live on page load) | **< 100ms** (sub-100ms DB cache with 6h TTL) | Instantaneous UI navigation |
| **Scraping Duration** | 10–15 seconds (sequential HTTP requests) | **1.5–2.5 seconds** (concurrent `asyncio.gather`) | **~80% faster** data gathering |
| **LLM Token & Cost** | 100% Pro model (expensive for scoring 50 topics) | **Two-Tier Routing**: Flash for scoring/extraction, Pro for writing | **~70% cost reduction**, higher throughput |
| **User Feedback** | Blind spinner for ~30 seconds | **Server-Sent Events (SSE)** live stage-by-stage stream | Real-time visibility into scraping, fact check, and drafting |
| **Editorial Control** | Fixed prompt format | **3 Tone & Structure Presets** (Deep Dive, Executive, Tutorial) | Tailored output suited to editorial needs |
| **System Resilience** | Single API failure breaks entire discovery | **Graceful Timeout Fallbacks** across sources | 99.9% pipeline reliability |

---

## 3. Two-Tier Model Routing Strategy

To balance speed, cost, and editorial quality:

1. **Tier 1 (High-Speed & Cost-Efficient: `gemini-1.5-flash` or `gpt-4o-mini`)**:
   - Scores 50+ candidate items from arXiv, HN, and blogs (0–100 pts) based on relevance and technical depth.
   - Extracts factual bullets, key metrics, and claims from scraped HTML.
   - Computes semantic similarity against existing articles for deduplication.
2. **Tier 2 (High-Reasoning & Literary Depth: `gemini-1.5-pro` or `gpt-4o`)**:
   - Synthesizes the final long-form technical essay (~1,500–3,000 words).
   - Generates executable code snippets, LaTeX mathematical formulas, and contextual citations.
   - Crafts compelling title, slug, excerpt, SEO metadata, and hero image generation prompt.

---

## 4. Frontend: In-App AI Dispatch Studio (`/admin/ai`)

Located at `/admin/ai` in the Next.js 14 editorial admin:

### A. UI Components:
1. **Sub-100ms Header & Controls**:
   - Status badge: *"10 topics curated • Last refreshed 2h ago"*.
   - **"Refresh Topics"** button: Triggers non-blocking background refresh with spinning indicator.
2. **Custom Input & Presets Bar**:
   - Input field: *"Paste an arXiv link, tech blog URL, or custom topic prompt..."*
   - Preset selector pills:
     - 🏛️ **Deep Architectural Analysis** (Default: ~2,500 words, deep code snippets, trade-offs)
     - ⚡ **Executive Briefing** (~1,000 words, high-level mechanism & market impact)
     - 🛠️ **Hands-On Tutorial** (~1,800 words, step-by-step code implementation)
   - Category dropdown selector (*Artificial Intelligence*, *Systems Architecture*, *Cognitive Science*, *Future of Computing*).
   - **"Synthesize Article"** button.
3. **Interactive 10-Topic Grid**:
   - 10 cards displayed with:
     - **Score Pill**: `Score: 94/100` (green/amber indicator).
     - **Category Badge**: e.g., `Systems Architecture`.
     - **Source Attribution**: `arXiv:2409.xxxxx`, `Hacker News (Score: 245)`, or `DeepMind Research`.
     - **Executive Summary**: 2-sentence rationale on why this topic matters right now.
     - **"Generate"** button with preset dropdown.
4. **Real-Time SSE Progress Stepper**:
   - Connects to `/api/admin/ai/generate-stream` using `EventSource`.
   - Displays live animated stage ticks:
     - 🔍 *Scraping 3 sources concurrently (1.8s)...*
     - 🧠 *Extracted 14 verified facts & checked contradictions (Flash)...*
     - ✍️ *Drafting technical Markdown and code examples (Pro)...*
     - ✅ *Draft saved as `AI_DRAFT` in database!*
5. **Instant Preview & Transition**:
   - Side-drawer preview showing the generated Markdown and citations.
   - Primary action: **"Open in Markdown Composer"** $\rightarrow$ navigates immediately to `/admin/articles/[id]/edit` for human review, editing, and publishing.

---

## 5. Backend Architecture & API Specifications

All logic is modularized in `backend/app/services/` and exposed via authenticated routes in `backend/app/routers/admin_ai.py`:

### A. Database Models (`backend/app/models/ai.py`):
```python
class AiTopic(Base):
    __tablename__ = "ai_topics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    summary = Column(Text, nullable=False)
    category = Column(String(100), nullable=False)
    source_type = Column(String(50), nullable=False)  # arxiv, hacker_news, frontier_blog, custom
    source_urls = Column(JSON, nullable=False)        # List of URLs
    score = Column(Float, nullable=False, index=True) # 0.0 - 100.0
    status = Column(String(50), default="DISCOVERED") # DISCOVERED, GENERATING, DRAFTED, DISCARDED
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    cached_until = Column(DateTime(timezone=True), nullable=False, index=True)
```

### B. Endpoints:
- **`GET /api/admin/ai/topics`**:
  - Returns cached active topics from `ai_topics`. Response time **< 100ms**.
  - If cache expired or empty, triggers background refresh.
- **`POST /api/admin/ai/discover`**:
  - Force-refreshes topics concurrently across arXiv, Hacker News, and Frontier blogs using `asyncio.gather`.
  - Scores candidates using Tier 1 model and deduplicates against `blog.db` articles.
  - Updates `ai_topics` and returns top 10.
- **`POST /api/admin/ai/generate-stream`**:
  - Server-Sent Events (SSE) endpoint: `text/event-stream`.
  - Streams stage updates (`scraping`, `fact_extraction`, `synthesizing`, `completed`).
  - Final payload yields `{ article_id, slug, title, status: "AI_DRAFT" }`.
- **`POST /api/admin/ai/generate`**:
  - Standard JSON endpoint for non-streaming fallback.

---

## 6. Scraping & Ingestion Engine (`httpx` + `BeautifulSoup`)

- **Parallel Scraping (`asyncio.gather`)**:
  - Concurrently fetches reference URLs with timeouts (max 5s per URL).
- **Clean Text Extraction**:
  - Parses semantic `<article>` or `<main>` tags.
  - Removes `<nav>`, `<footer>`, `<script>`, `<style>`, ads, and cookie banners.
  - Truncates raw text to **3,000 tokens** of high-density facts to prevent context dilution.
  - Extracts author, publication date, publisher, and outbound citation links.

---

## 7. BlogApp Core Updates

1. **`backend/app/models/article.py`**:
   - Add `AI_DRAFT = "AI_DRAFT"` to `ArticleStatus` enum.
2. **`frontend/src/types/index.ts`**:
   - Add `'AI_DRAFT'` to `ArticleStatus` type.
3. **`frontend/src/app/admin/articles/page.tsx`**:
   - Add **"AI Drafts"** filter badge in the article management table.
4. **`frontend/src/app/admin/layout.tsx`**:
   - Add **"AI Studio"** link to sidebar navigation with a `Sparkles` icon.

---

## 8. Verification Plan (Version 4)

### Automated Tests
- `backend/tests/test_ai_caching.py`: Verifies sub-100ms topic retrieval from database and TTL expiration.
- `backend/tests/test_parallel_scraper.py`: Tests concurrent scraping with mock HTTP server and timeout fallbacks.
- `backend/tests/test_model_routing.py`: Verifies Tier 1 model handles scoring/facts and Tier 2 handles synthesis.
- `backend/tests/test_sse_stream.py`: Tests SSE endpoint event formatting and error handling.
- `backend/tests/test_admin_ai_router.py`: Tests discovery, generation, and draft creation with `status: "AI_DRAFT"`.

### Manual End-to-End Verification
1. Open [http://localhost:3000/admin/ai](http://localhost:3000/admin/ai) $\rightarrow$ Verify page loads instantaneously (<100ms).
2. Click "Refresh Topics" $\rightarrow$ Verify 10 scored cards update in parallel.
3. Select a topic and pick preset "Deep Architectural Analysis" $\rightarrow$ Click "Synthesize".
4. Verify SSE stream shows live ticks for scraping, fact extraction, and synthesis.
5. Verify article is saved as `AI_DRAFT` and click "Open in Markdown Composer".
6. Verify full editor loads with Markdown, code snippets, and citations ready for human review.
