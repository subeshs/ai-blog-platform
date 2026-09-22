# 🤖 BlogAI-Service

> **Autonomous AI Content Microservice & In-App Web Studio Engine**  
> High-performance, decoupled microservice for multi-source feed ingestion, intelligent web scraping, two-tier LLM synthesis, and Server-Sent Events (SSE) streaming directly into the Blog platform.

---

## 🌟 Architecture Overview

```
┌────────────────────────────────────────────────────────────────────────┐
│               BlogApp Frontend (Next.js - Port 3000)                  │
│                     In-App Studio: /admin/ai                          │
└──────────────┬───────────────────────────────────────────▲─────────────┘
               │                                           │
               │ POST /api/generate-stream (SSE)           │ Live Progress Stepper
               │ GET  /api/topics (sub-100ms)              │ 1-Click Transition
               ▼                                           │
┌──────────────────────────────────────────────────────────┴─────────────┐
│                 BlogAI-Service (FastAPI - Port 8001)                   │
├────────────────────────────────────────────────────────────────────────┤
│  1. Ingestion Engine (Google News, Hacker News Algolia, arXiv, RSS)    │
│  2. Asynchronous Web Scraper (Noise removal, 3,000-word density cap)   │
│  3. Scoring & Deduplication (0–100 ranking, Levenshtein title check)   │
│  4. Two-Tier LLM Synthesis (Tier 1: Fact Extraction | Tier 2: Writer)  │
│  5. Dual Logging System (logs/app.log & logs/llm_api.log)              │
│  6. SQLite Local Cache (agent.db, 6-hour TTL)                          │
└──────────────┬─────────────────────────────────────────────────────────┘
               │
               │ POST /api/admin/articles (status="AI_DRAFT")
               ▼
┌────────────────────────────────────────────────────────────────────────┐
│                BlogApp Backend (FastAPI - Port 8000)                   │
│                     PostgreSQL / SQLite Database                       │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Key Features

1. **Decoupled Microservice**: Zero direct database or ORM dependencies on `BlogApp`. Communicates strictly over typed REST endpoints with automatic JWT renewal.
2. **Generalized Multi-Domain Ingestion**: Not restricted to tech—searches any keyword (politics, clean energy, finance, healthcare, sports, science) across 4 live feed sources.
3. **Sub-100ms Topic Caching**: Topics are pre-scored and cached in SQLite (`agent.db`) with a 6-hour TTL for instant dashboard loading.
4. **Universal AI Provider ($0 / Low Cost)**: Compatible with standard OpenAI API schema:
   - **Google Gemini Free Tier** (1,500 req/day free, e.g., `gemini-3.5-flash-lite`, `gemini-3.6-flash`)
   - **Groq Cloud Free Tier** (Ultra-fast Llama 3.3)
   - **OpenRouter Free Models** (`:free` tagged models)
   - **DeepSeek API** (< $0.05 per 100 articles)
   - **Local Ollama** ($0 offline, e.g. `llama3.2:3b`, `llama3.3:70b`)
5. **Two-Tier LLM Routing**:
   - **Tier 1 (Extraction)**: Fast fact extraction (core thesis, key facts, metrics, quotes).
   - **Tier 2 (Synthesis)**: Technical authoring into GitHub-Flavored Markdown with YAML frontmatter matching tone presets (`DEEP_DIVE`, `EXECUTIVE`, `TUTORIAL`).
6. **Dual Logging System**:
   - `logs/app.log`: Module categories, timestamps, log levels, and application events.
   - `logs/llm_api.log`: Dedicated log with latency, exact token usage (`prompt_tokens`, `completion_tokens`, `total_tokens`), and trimmed input/output previews.
7. **Strict Editorial Governance**: Every synthesized article is saved with `status: "AI_DRAFT"`. Zero auto-publishing without human editorial review.

---

## 📁 Directory Structure

```
BlogAI-Service/
├── app/
│   ├── client/
│   │   └── blog_client.py       # Async REST client for BlogApp (JWT auto-renewal)
│   ├── models/
│   │   └── topic.py             # SQLAlchemy CachedTopic model for agent.db
│   ├── providers/
│   │   ├── base.py              # Abstract base provider interface
│   │   └── universal_provider.py# OpenAI-compatible provider (Gemini, Groq, Ollama)
│   ├── routers/
│   │   └── agent.py             # FastAPI routes (/topics, /discover, /generate-stream)
│   ├── services/
│   │   ├── feed_service.py      # Multi-source ingestion (Google News, HN, arXiv, RSS)
│   │   ├── scoring_service.py   # 0–100 scoring & deduplication against existing posts
│   │   ├── scraper_service.py   # Async HTML scraper with noise removal & density cap
│   │   └── synthesis_service.py # Orchestrator mapping pipeline output to BlogApp schema
│   ├── config.py                # Pydantic Settings loaded from .env
│   ├── database.py              # SQLite engine and session factory for agent.db
│   ├── logger.py                # Dual rotating file logger (app.log & llm_api.log)
│   └── main.py                  # FastAPI application entrypoint & lifespan
├── logs/
│   ├── app.log                  # Application logs with categories and timestamps
│   └── llm_api.log              # Dedicated LLM API logs (tokens, latency, previews)
├── tests/                       # 16 unit tests covering all components
│   ├── conftest.py
│   ├── test_agent_router.py
│   ├── test_blog_client.py
│   ├── test_feed_service.py
│   ├── test_scoring_service.py
│   ├── test_scraper_service.py
│   └── test_synthesis_service.py
├── test_llm.py                  # Standalone verification script for live LLM calls
├── .env.example                 # Documented environment variable template
├── .gitignore                   # Ignores .env, logs/, agent.db, __pycache__
└── requirements.txt             # Python dependencies
```

---

## ⚙️ Configuration (`.env`)

Create a `.env` file in `BlogAI-Service/` (or copy from `.env.example`):

```env
PORT=8001
HOST=0.0.0.0
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# BlogApp Connection Settings
BLOG_API_URL=http://localhost:8000/api
BLOG_ADMIN_EMAIL=editor@blogplatform.local
BLOG_ADMIN_PASSWORD=admin12345

# Universal AI Provider Settings (e.g., Google Gemini Free Tier)
AI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
AI_API_KEY=your_gemini_or_groq_api_key_here
TIER1_MODEL=gemini-3.5-flash-lite
TIER2_MODEL=gemini-3.5-flash-lite

# Token Control Limits
TIER1_MAX_TOKENS=1000
TIER2_MAX_TOKENS=4000

# Simulation Mode (false = fail fast on API errors; true = fallback to simulation)
ALLOW_SIMULATION=false

# Cache Settings
DATABASE_URL=sqlite:///./agent.db
CACHE_TTL_HOURS=6
```

---

## 🔄 How It Works (Start to End)

### 1. Service Startup (`app/main.py`)
1. **Logging Initialization**: `setup_logging()` creates the `logs/` directory and attaches rotating file handlers (`logs/app.log` and `logs/llm_api.log`).
2. **Database Initialization**: The FastAPI `lifespan` runs `init_db()`, ensuring SQLite tables exist in `agent.db`.
3. **CORS Configuration**: Grants permissions to `http://localhost:3000` for seamless browser communication.
4. **Server Start**: Uvicorn listens on port `8001`.

### 2. Topic Discovery & Caching
1. User searches a keyword in `/admin/ai` or loads trending topics.
2. `GET /api/topics?query=...` checks `agent.db`:
   - If cached topics exist within `CACHE_TTL_HOURS` (6 hours), returns them in `< 100ms`.
   - If missing or stale, triggers `feed_service.aggregate_all()`.
3. `feed_service` queries 4 sources in parallel:
   - **Google News RSS**: Topical headlines and breaking developments.
   - **Hacker News Algolia**: Technical discussions, launches, and discussions.
   - **arXiv API**: Research papers, preprints, and academic breakthroughs.
   - **Frontier RSS**: Curated technology and world news feeds.
4. `scoring_service`:
   - Queries `BlogApp` for existing article titles.
   - Deduplicates using title similarity (avoids rewriting existing topics).
   - Computes a composite 0–100 score based on freshness, relevance, and source authority.
   - Saves the top 10 topics to SQLite `agent.db`.

### 3. Real-Time Article Synthesis (SSE Stream)
When an editor selects a topic and clicks **"Synthesize Article"**:

1. Client sends `POST /api/generate-stream`.
2. **Stage 1: Scraping** (`event: scraping`):
   - Scrapes reference URLs concurrently using `httpx` and `BeautifulSoup`.
   - Strips navigational noise, ads, footers, and scripts.
   - Caps text density at 3,000 words to conserve token context.
3. **Stage 2: Fact Extraction** (`event: extracting`):
   - Tier 1 LLM call analyzes the scraped text.
   - Extracts structured JSON: `core_thesis`, `key_facts`, `technical_metrics`, `notable_quotes`.
   - Logs tokens and latency to `logs/llm_api.log`.
4. **Stage 3: Markdown Synthesis** (`event: synthesizing`):
   - Tier 2 LLM receives extracted facts, references, and the selected tone (`DEEP_DIVE`, `EXECUTIVE`, `TUTORIAL`).
   - Produces clean GitHub-Flavored Markdown with YAML frontmatter (`title`, `excerpt`, `tags`).
   - Logs tokens and latency to `logs/llm_api.log`.
5. **Stage 4: Draft Creation** (`event: saving`):
   - `blog_client` authenticates with `BlogApp` using editor credentials.
   - Resolves category ID and submits payload with `status="AI_DRAFT"`.
6. **Stage 5: Completion** (`event: completed`):
   - Emits article ID and slug to the client.
   - In-App Web Studio displays the 1-click modal to open the article editor (`/admin/articles/[id]/edit`).

---

## 📡 API Reference

### `GET /health`
Returns service status, configured models, and simulation mode.

**Response:**
```json
{
  "status": "healthy",
  "service": "BlogAI-Service",
  "port": 8001,
  "ai_base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
  "tier1_model": "gemini-3.5-flash-lite",
  "tier2_model": "gemini-3.5-flash-lite",
  "simulation_mode": false
}
```

---

### `GET /api/topics?query={keyword}`
Returns cached or freshly discovered topics scored 0–100.

**Response:**
```json
[
  {
    "id": 1,
    "query_keyword": "Quantum Computing",
    "title": "Quantum Error Mitigation at Scale",
    "summary": "Recent empirical breakthroughs demonstrate 3.4x error reduction...",
    "source": "arXiv",
    "source_url": "https://arxiv.org/abs/2501.99999",
    "score": 92,
    "category_suggestion": "Technology",
    "discovered_at": "2026-09-21T00:55:00"
  }
]
```

---

### `POST /api/discover`
Forces live feed retrieval, ranking, and cache refresh.

**Request:**
```json
{
  "query": "Clean Energy"
}
```

---

### `POST /api/generate-stream`
Server-Sent Events (SSE) streaming synthesis pipeline.

**Request:**
```json
{
  "topic_title": "Quantum Error Mitigation at Scale",
  "reference_urls": ["https://arxiv.org/abs/2501.99999"],
  "tone_preset": "DEEP_DIVE",
  "category_name": "Technology",
  "auto_save": false
}
```

**SSE Event Stream (Preview-First Flow, `auto_save=false`):**
```
event: scraping
data: {"stage": "scraping", "message": "Scraping 1 reference sources..."}

event: extracting
data: {"stage": "extracting", "message": "Extracting key facts and metrics via Tier 1..."}

event: synthesizing
data: {"stage": "synthesizing", "message": "Synthesizing full article in DEEP_DIVE tone..."}

event: preview
data: {
  "stage": "preview",
  "message": "AI Draft generated successfully. Ready for preview and review.",
  "draft": {
    "title": "Quantum Error Mitigation at Scale: Architectural Breakdown",
    "excerpt": "A deep dive into quantum error mitigation...",
    "content_markdown": "## Core Architectural Foundations\n\n...",
    "suggested_tags": ["Quantum", "Physics", "Architecture"],
    "category_id": 10,
    "sources": [{"title": "arXiv preprint", "url": "https://arxiv.org/abs/2501.99999"}],
    "status": "AI_DRAFT"
  }
}
```

---

### `POST /api/save-draft`
Explicitly saves a reviewed/edited draft into BlogApp as an `AI_DRAFT`.

**Request:**
```json
{
  "title": "Quantum Error Mitigation at Scale: Architectural Breakdown",
  "excerpt": "A deep dive into quantum error mitigation...",
  "content_markdown": "## Core Architectural Foundations\n\n...",
  "category_id": 10,
  "sources": [{"title": "arXiv preprint", "url": "https://arxiv.org/abs/2501.99999"}],
  "status": "AI_DRAFT"
}
```

**Response:**
```json
{
  "id": 42,
  "title": "Quantum Error Mitigation at Scale: Architectural Breakdown",
  "slug": "quantum-error-mitigation-at-scale",
  "status": "AI_DRAFT"
}
```

---

## 📊 Dual Logging System

### 1. Application Logs: `logs/app.log`
Tracks categorized events with timestamps, log levels, and module names:
```log
2026-09-21 00:56:54,955 [INFO] [blog_ai_service.universal_provider]: Initialized UniversalAIProvider with base_url=...
2026-09-21 00:56:56,436 [INFO] [blog_ai_service]: [LLM CALL] [Tier 1: Fact Extraction] model=gemini-3.5-flash-lite status=SUCCESS latency=1.48s tokens=277 (prompt=136, completion=141)
2026-09-21 00:57:03,156 [INFO] [blog_ai_service]: [LLM CALL] [Tier 2: Markdown Synthesis] model=gemini-3.5-flash-lite status=SUCCESS latency=6.71s tokens=1975 (prompt=366, completion=1609)
```

### 2. Dedicated LLM API Logs: `logs/llm_api.log`
Structured JSON record per LLM call containing exact token breakdown and trimmed previews:
```json
{
  "timestamp": "2026-09-21T00:56:56.436Z",
  "stage": "Tier 1: Fact Extraction",
  "model": "gemini-3.5-flash-lite",
  "status": "SUCCESS",
  "latency_seconds": 1.48,
  "tokens": {
    "prompt_tokens": 136,
    "completion_tokens": 141,
    "total_tokens": 277
  },
  "input_preview": "Topic: usage of bat and ball...",
  "output_preview": "{\"core_thesis\": \"...\"}"
}
```

---

## ⏰ Autonomous Scheduled Jobs & CLI Execution (Phase 3)

BlogAI-Service features a **$0 extra hosting cost** in-process scheduler and modular background jobs that can be executed autonomously or on-demand via the CLI.

### 1. In-Process Scheduler
- Embedded via `APScheduler` directly in the FastAPI event loop—requires no separate cron daemon or paid cloud add-on.
- Completely controlled via the `/admin/ai` studio UI:
  - **ON/OFF Switch**: Toggle background discovery anytime.
  - **Configurable Frequency**: 30m, 1h, 3h, 6h, 12h, 24h.
  - **Database Keywords Watchlist**: Tracked topics saved in `agent.db`.
  - **Run Now**: Trigger an immediate out-of-band execution.

### 2. Standalone Modular Jobs (`jobs/`)
All jobs can be executed directly from your terminal or scheduled by any cron runner:

```bash
# Universal runner (lists all available jobs)
python -m jobs.runner --help

# Run Topic Discovery across target keywords
python -m jobs.runner discover_topics --query "Clean Energy" --limit 5

# Research a specific topic and extract structured facts
python -m jobs.runner research_topic --topic "Quantum Error Mitigation" --urls "https://..."

# Run full 2-tier synthesis and save AI_DRAFT to BlogApp with Telegram alert
python -m jobs.runner generate_article --topic "Future of Fusion" --tone DEEP_DIVE
```

### 3. Telegram Bot Notifications (Outbound)
Configure automated alerts in `.env`:
```env
TELEGRAM_BOT_TOKEN=123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ
TELEGRAM_CHAT_ID=-1001234567890
NOTIFY_ON_DISCOVERY=true
NOTIFY_ON_DRAFT=true
```
- **Discovery Alert**: Sent when scheduled discovery identifies high-scoring topics ($\ge 85$).
- **Draft Alert**: Sent when a new article draft is synthesized, with excerpt, reading time, and direct review link.
- *Graceful degradation*: If Telegram keys are omitted, jobs log events without errors.

---

## 🧪 Testing & Verification

### Run Unit Tests
```bash
cd d:\project\Blog\BlogAI-Service
& "..\BlogApp\backend\.venv\Scripts\python.exe" -m pytest tests
```
*Expected: 23 passed in ~3.7s (including scheduler, jobs, and notification tests).*

### Run Live LLM Verification Script
```bash
& "..\BlogApp\backend\.venv\Scripts\python.exe" test_llm.py
```
*Executes live Tier 1 extraction and Tier 2 synthesis against your configured provider and updates `logs/`.*

---

## 🏃‍♂️ Running the Microservice

```powershell
cd d:\project\Blog\BlogAI-Service
& "..\BlogApp\backend\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

The service will be live at `http://localhost:8001`. Health check available at `http://localhost:8001/health`.

---

## 🐳 Docker Deployment

### 1. Build and Run Standalone (BlogAI-Service only)

```bash
cd BlogAI-Service

# Build the Docker image
docker build -t blog-ai-service:latest .

# Run with docker-compose
docker compose up -d

# View container logs
docker compose logs -f ai-service
```

### 2. Run Full Unified Stack (BlogApp + BlogAI-Service)

To run the complete platform (PostgreSQL, Backend, Frontend, and AI Service):

```bash
cd BlogApp
docker compose up -d
```
The services will be available at:
- Frontend: `http://localhost:3000`
- BlogApp API: `http://localhost:8000`
- AI Service: `http://localhost:8001`
- PostgreSQL: `localhost:5432`

