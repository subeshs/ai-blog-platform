# Implementation Plan: Standalone AI Content Service & In-App Studio (Phase 2 - Version 5)

> **Document Status**: Current Working Plan (Version 5)  
> **Approach**: Standalone AI Content Microservice (`BlogAI-Service`) + In-App `/admin/ai` Web Studio in `BlogApp` + Multi-Source Ingestion (arXiv, Hacker News, Frontier Blogs) + Asyncio Parallel Scraping + Sub-100ms Topic Caching + Two-Tier Model Routing (Flash/Pro) + Zero Auto-Publish (`AI_DRAFT`) via `BlogApp` REST APIs. (Telegram Bot deferred to Phase 3).

---

## 1. System Architecture (Version 5)

```mermaid
graph TD
    subgraph S1["External Information Sources"]
        A1["arXiv API: cs.AI & cs.LG"]
        A2["Hacker News API: Score > 100"]
        A3["Frontier Blogs: DeepMind, OpenAI, Anthropic"]
    end

    subgraph S2["BlogAI-Service (Standalone Service - Port 8001)"]
        B["Parallel Aggregator (asyncio.gather)"]
        A1 -->|"Async Fetch"| B
        A2 -->|"Async Fetch"| B
        A3 -->|"Async Fetch"| B
        B -->|"Tier 1 Model: Scoring & Dedup"| C[("Cached Topics - 6h TTL")]
        C --> D["Agent REST API & SSE Generator"]
        D -->|"Concurrently Scrape Sources"| E["Async Scraper (httpx + BS4)"]
        E -->|"Tier 1 Model: Fact Extraction"| F["Fact Verification"]
        F -->|"Tier 2 Model: Authoritative Synthesis"| G["Markdown Synthesis (Code, Math, Citations)"]
    end

    subgraph S3["BlogApp Platform (Core - Ports 3000 & 8000)"]
        H["In-App AI Studio: /admin/ai"]
        H -->|"1. Fetch Topics / Trigger Generate"| D
        D -.->|"SSE Live Progress Stream"| H
        G -->|"2. POST /api/admin/articles (status: AI_DRAFT)"| I["BlogApp REST API (/api/...)"]
        I --> J[("Database: blog.db")]
        H -->|"3. 1-Click Transition"| K["Markdown Composer (/admin/articles/id/edit)"]
        K --> L{"Human Editorial Decision"}
        L -->|"Approve & Publish"| M["Status: PUBLISHED"]
        L -->|"Edit in Composer"| N["Revise Markdown"]
        L -->|"Discard"| O["Status: ARCHIVED"]
    end

    subgraph S4["Phase 3: Telegram Bot (Deferred)"]
        P["Telegram Bot Notifications and Mobile Approvals"]
    end
```

---

## 2. Key Architecture Principles (Version 5)

1. **Strict Service Independence**:
   - `BlogAI-Service` is an entirely separate project (`d:\project\BlogAI-Service`).
   - It has **zero direct dependency** on `BlogApp`'s internal models, database, or ORM.
   - It communicates with `BlogApp` **strictly via authenticated REST APIs** using a typed HTTP client (`BlogAppClient`).
2. **In-App Editorial Command Center (`/admin/ai`)**:
   - The editor manages everything from `BlogApp`'s Next.js web interface at `/admin/ai`.
   - The frontend calls `BlogAI-Service` for discovery, streaming progress, and synthesis.
3. **Core Optimizations Retained**:
   - **Parallel Async Ingestion & Scraping**: `asyncio.gather` for sub-2.5s scraping duration.
   - **Sub-100ms Topic Caching**: Discovered topics cached with 6-hour TTL.
   - **Two-Tier Model Routing**: Fast/cheap model (Gemini Flash / GPT-4o-mini) for scoring & fact extraction; deep reasoning model (Gemini Pro / GPT-4o) for long-form synthesis (~70% cost savings).
   - **Server-Sent Events (SSE)**: Real-time progress updates streamed to the UI.
   - **3 Editorial Presets**: Deep Architectural Analysis, Executive Briefing, Hands-On Tutorial.
4. **Zero Auto-Publish Rule**:
   - The AI service submits articles with `status: "AI_DRAFT"`.
   - Human review and approval in `BlogApp` is strictly required to transition `AI_DRAFT` $\rightarrow$ `PUBLISHED`.
5. **Telegram Bot**:
   - Deferred to Phase 3.

---

## 3. Frontend: In-App AI Dispatch Studio (`/admin/ai`)

Located in `BlogApp` at `frontend/src/app/admin/ai/page.tsx`:

### A. UI Components:
1. **Sub-100ms Header & Controls**:
   - Status badge: *"10 topics curated • Last refreshed 2h ago"*.
   - **"Refresh Topics"** button: Triggers background refresh in `BlogAI-Service`.
2. **Custom Input & Presets Bar**:
   - Input field: *"Paste an arXiv link, tech blog URL, or custom topic prompt..."*
   - Preset selector pills:
     - 🏛️ **Deep Architectural Analysis** (Default: ~2,500 words, deep code snippets, trade-offs)
     - ⚡ **Executive Briefing** (~1,000 words, high-level mechanism & market impact)
     - 🛠️ **Hands-On Tutorial** (~1,800 words, step-by-step code implementation)
   - Category dropdown selector (*Artificial Intelligence*, *Systems Architecture*, *Cognitive Science*, *Future of Computing*).
   - **"Synthesize Article"** button.
3. **Interactive 10-Topic Card Grid**:
   - 10 cards displayed with:
     - **Relevance Score Pill**: e.g., `Score: 94/100` (green/amber indicator).
     - **Category Badge**: e.g., `Artificial Intelligence`.
     - **Source Attribution**: `arXiv:2409.xxxxx`, `Hacker News (Score: 245)`, or `DeepMind Research`.
     - **Executive Summary**: 2-sentence rationale on why this topic matters right now.
     - **"Generate Article"** action button.
4. **Real-Time SSE Progress Stepper**:
   - Connects to `BlogAI-Service` `/api/generate-stream` using `EventSource`.
   - Displays live animated stage ticks:
     - 🔍 *Scraping 3 sources concurrently (1.8s)...*
     - 🧠 *Extracted 14 verified facts & checked contradictions (Flash)...*
     - ✍️ *Drafting technical Markdown and code examples (Pro)...*
     - ✅ *Draft saved as `AI_DRAFT` in database!*
5. **Direct 1-Click Transition to Markdown Composer**:
   - When generation finishes, displays a modal with **"Open in Markdown Editor"** $\rightarrow$ navigates straight to `/admin/articles/[id]/edit` for review and publishing.

---

## 4. `BlogAI-Service` Project Structure (Standalone)

```
BlogAI-Service/
├── app/
│   ├── config.py              # Environment variables (AI_PROVIDER, BLOG_API_URL, etc.)
│   ├── main.py                # FastAPI entrypoint (Port 8001)
│   ├── client/
│   │   └── blog_app_client.py # Typed HTTP client calling BlogApp REST APIs
│   ├── models/
│   │   └── topic.py           # SQLite topic cache model
│   ├── providers/
│   │   ├── base.py            # AIProvider & SearchProvider interfaces
│   │   ├── gemini.py          # Gemini Flash & Pro implementation
│   │   ├── openai.py          # OpenAI implementation
│   │   └── claude.py          # Claude implementation
│   ├── services/
│   │   ├── discovery.py       # Multi-source ingestion (arXiv, HN, Blogs)
│   │   ├── scraper.py         # Concurrent httpx + BeautifulSoup scraper
│   │   └── synthesis.py       # Two-tier synthesis pipeline
│   └── routers/
│       └── agent.py           # /api/topics, /api/discover, /api/generate-stream
├── requirements.txt
└── .env.example
```

### Key API Endpoints of `BlogAI-Service`:
- **`GET /api/topics`**: Returns cached top 10 topics (<100ms response).
- **`POST /api/discover`**: Fetches arXiv, Hacker News, and Frontier blogs concurrently using `asyncio.gather`. Scores and deduplicates against `BlogApp` dispatches via `blog_app_client.get_articles()`.
- **`POST /api/generate-stream`**: Server-Sent Events (SSE) endpoint:
  1. Concurrently scrapes reference URLs via `asyncio.gather`.
  2. Extracts facts via Tier 1 model (Flash/mini).
  3. Synthesizes Markdown via Tier 2 model (Pro/4o).
  4. Calls `BlogAppClient.create_article(status="AI_DRAFT")`.
  5. Emits `completed` event with `article_id` and `slug`.

---

## 5. `BlogApp` Platform Updates (Minimal & Non-Invasive)

Only minimal updates needed in `BlogApp` to support the integration:
1. **`backend/app/models/article.py`**:
   - Add `AI_DRAFT = "AI_DRAFT"` to `ArticleStatus` enum.
2. **`frontend/src/types/index.ts`**:
   - Add `'AI_DRAFT'` to `ArticleStatus` union type.
3. **`frontend/src/app/admin/articles/page.tsx`**:
   - Add **"AI Drafts"** filter badge in the article management table.
4. **`frontend/src/app/admin/layout.tsx`**:
   - Add **"AI Studio"** link to sidebar navigation with a `Sparkles` icon.
5. **`frontend/src/app/admin/ai/page.tsx`**:
   - The new In-App AI Studio page connecting to `BlogAI-Service`.

---

## 6. Verification Plan (Version 5)

### Automated Tests
- `BlogAI-Service/tests/test_blog_app_client.py`: Tests authentication, deduplication queries, and draft creation against `BlogApp` API.
- `BlogAI-Service/tests/test_ingestion_parallel.py`: Tests concurrent arXiv, Hacker News, and RSS parsers with `asyncio.gather`.
- `BlogAI-Service/tests/test_scraper.py`: Tests `httpx` + `BeautifulSoup` content cleaner and citation extractor.
- `BlogAI-Service/tests/test_two_tier_routing.py`: Verifies Tier 1 handles scoring/facts and Tier 2 handles synthesis.
- `BlogAI-Service/tests/test_sse_stream.py`: Tests SSE endpoint formatting and payload delivery.

### Manual End-to-End Verification
1. Start `BlogApp` (`uvicorn` on 8000, Next.js on 3000) and `BlogAI-Service` (`uvicorn` on 8001).
2. Open [http://localhost:3000/admin/ai](http://localhost:3000/admin/ai) $\rightarrow$ Verify "AI Studio" navigation item and instant sub-100ms topic load.
3. Click "Refresh Topics" $\rightarrow$ Verify 10 scored cards update in parallel.
4. Click "Generate Article" with preset "Deep Architectural Analysis".
5. Verify SSE stream shows live ticks (Scraping $\rightarrow$ Facts $\rightarrow$ Synthesis).
6. Verify draft is created in `BlogApp` with `status: "AI_DRAFT"` and "Open in Markdown Editor" appears.
7. Click button $\rightarrow$ Verify editor loads the Markdown content with citations, and review/publish flow works cleanly.
