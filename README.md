# 🧠 AI-Powered Editorial & Publishing Platform

A modern, high-velocity blogging and publishing platform augmented by an autonomous AI research and drafting engine. Built with a **decoupled microservices architecture** that keeps human editors in control with a strict **Preview-First / Zero Auto-Publish** workflow.

---

## 💡 The Baseline Idea

Traditional content management systems (CMS) either lack intelligence or indiscriminately auto-generate low-quality, hallucinated content directly into production. 

This platform bridges that gap by treating AI as an **autonomous research assistant and draft writer**, not an unsupervised publisher:

1. **Autonomous Trend Discovery**: Aggregates live headlines, preprints, and discussions across **Google News RSS**, **Hacker News (Algolia)**, **arXiv**, and **Frontier AI labs** (DeepMind, OpenAI, MIT Tech Review) concurrently.
2. **Deterministic 0–100 Ranking**: Heuristic scoring (source authority, keyword recall, content substance) and Levenshtein title deduplication against existing database articles ensure only fresh, relevant topics are suggested with **zero LLM cost or latency**.
3. **Two-Tier LLM Architecture**:
   - **Tier 1 (Fact Extractor)**: Reads scraped reference pages, strips boilerplate, and extracts verified claims, metrics, and core theses.
   - **Tier 2 (Markdown Writer)**: Takes the verified facts and drafts structured, long-form essays matching the chosen tone (`DEEP_DIVE`, `EXECUTIVE`, or `TUTORIAL`).
4. **Human-in-the-Loop (Zero Auto-Publish)**: Articles are never published directly. They are streamed in real time to the **In-App AI Studio** via Server-Sent Events (SSE) into an interactive preview modal. Editors can review, edit markdown, and explicitly save as `AI_DRAFT` for final editorial approval.
5. **Provider Agnostic ($0 / Low Cost)**: Compatible with standard OpenAI API schemas, enabling seamless use of Google Gemini Free Tier, Groq (Llama 3.3), DeepSeek, OpenRouter, or local Ollama ($0 offline).

---

## 🏗️ System Architecture

```mermaid
graph TD
    subgraph Browser ["Client Layer (Browser)"]
        UI["Next.js 14 Frontend (:3000)<br/>• Reader Platform<br/>• Admin Panel<br/>• AI Web Studio (/admin/ai)"]
    end

    subgraph CorePlatform ["Core Platform (:8000)"]
        Backend["FastAPI Backend<br/>• JWT Auth & RBAC<br/>• Article Lifecycle (AI_DRAFT)<br/>• Categories & Tags"]
        Postgres[("PostgreSQL Database<br/>• Articles & Users<br/>• Categories & Tags")]
        Backend --> Postgres
    end

    subgraph AIService ["AI Microservice (:8001)"]
        AIRouter["FastAPI Service<br/>• /api/topics (sub-10ms)<br/>• /api/discover<br/>• /api/generate-stream (SSE)<br/>• /api/save-draft"]
        Scorer["Heuristic Scorer & Deduplicator"]
        SQLite[("agent.db (SQLite)<br/>• 6-Hour Topic Cache")]
        Scraper["Async Scraper (httpx + BS4)<br/>• 3,000-word density cap"]
        Provider["Universal AI Provider<br/>• Tier 1: Fact Extraction<br/>• Tier 2: Essay Synthesis"]
        
        AIRouter --> Scorer
        Scorer --> SQLite
        AIRouter --> Scraper
        Scraper --> Provider
    end

    subgraph ExternalSources ["External Ingestion & Models"]
        Feeds["Live Feeds:<br/>• Google News RSS<br/>• Hacker News API<br/>• arXiv API<br/>• Frontier RSS"]
        LLM["LLM Providers:<br/>• Gemini Free Tier<br/>• Groq / DeepSeek<br/>• Local Ollama ($0)"]
    end

    %% Connections
    UI -- "Browse & Read" --> Backend
    UI -- "Discover & Synthesize (SSE)" --> AIRouter
    AIRouter -- "Verify Duplicates & Save AI_DRAFT" --> Backend
    AIRouter -- "Parallel Ingest" --> Feeds
    Provider -- "2-Tier Synthesis" --> LLM
```

---

## 📂 Repository Structure

```
.
├── BlogApp/                      # Core Publishing Platform
│   ├── backend/                  # FastAPI REST API (Port 8000)
│   │   ├── app/
│   │   │   ├── models/           # SQLAlchemy models (Article, User, Category)
│   │   │   ├── routers/          # Auth, Articles, Admin, Categories
│   │   │   └── seed.py           # Dev database seeder
│   │   └── Dockerfile
│   ├── frontend/                 # Next.js 14 App Router (Port 3000)
│   │   ├── src/
│   │   │   ├── app/              # Reader routes & /admin/ai (AI Studio)
│   │   │   ├── components/       # UI components & MarkdownRenderer
│   │   │   └── lib/              # API clients & SSR utilities
│   │   └── Dockerfile
│   └── docker-compose.yml        # Unified 4-service stack composition
│
├── BlogAI-Service/               # Standalone AI Research & Synthesis Microservice
│   ├── app/                      # FastAPI App (Port 8001)
│   │   ├── client/               # Service-to-service BlogApp client (JWT auth)
│   │   ├── providers/            # OpenAI-compatible Universal AI Provider
│   │   ├── routers/              # Agent endpoints & SSE streaming
│   │   ├── services/             # Feeds, Scraping, Scoring & Synthesis
│   │   ├── database.py           # SQLite agent.db connection
│   │   └── logger.py             # Dual logging (app.log & llm_api.log)
│   ├── tests/                    # 18 automated unit tests (100% pass)
│   ├── Dockerfile                # Lightweight container image with healthcheck
│   └── docker-compose.yml        # Standalone microservice container definition
│
├── docs/                         # Architecture designs & Phase 2 specifications
├── .gitattributes                # Normalized cross-platform line endings (LF)
├── .gitignore                    # Global secret & build artifact protection
└── pyrightconfig.json            # IDE language server configuration
```

---

## 🚀 Quick Start

### Option 1: Run with Docker Compose (Recommended)

Run the entire platform (PostgreSQL, Core Backend, Frontend, and AI Service) with a single command:

```bash
# 1. Configure environment files
cp BlogApp/.env.example BlogApp/.env
cp BlogAI-Service/.env.example BlogAI-Service/.env

# 2. Add your Gemini / Groq API key in BlogAI-Service/.env (or leave blank for simulation)
# AI_API_KEY=your_key_here

# 3. Start all services
cd BlogApp
docker compose up -d
```

All services will be live:
- **Reader & Editorial Studio**: [http://localhost:3000](http://localhost:3000) (AI Studio at [`/admin/ai`](http://localhost:3000/admin/ai))
- **Core Platform API**: [http://localhost:8000](http://localhost:8000) (Swagger Docs at `/docs`)
- **AI Microservice**: [http://localhost:8001](http://localhost:8001) (Health check at `/health`)
- **PostgreSQL**: `localhost:5432`

---

### Option 2: Local Development (Bare Metal)

#### 1. Core Backend (`BlogApp/backend`)
```powershell
cd BlogApp\backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

#### 2. Frontend (`BlogApp/frontend`)
```powershell
cd BlogApp\frontend
npm install
npm run dev
```

#### 3. AI Service (`BlogAI-Service`)
```powershell
cd BlogAI-Service
# Uses the same virtual environment or a dedicated one
..\BlogApp\backend\.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

---

## 📝 Editorial Workflow (In-App Web Studio)

1. **Browse or Search Topics**:
   - Open `/admin/ai`.
   - Topics load in **< 10ms** from `agent.db` cache.
   - Search any custom keyword (e.g. `"Quantum Computing"`, `"Global Economy"`) to trigger a live multi-source crawl across Google News, Hacker News, arXiv, and Frontier RSS.
2. **Select Tone & Options**:
   - Choose an editorial tone:
     - `DEEP_DIVE`: Comprehensive technical investigation with architectural diagrams and trade-offs.
     - `EXECUTIVE`: High-level strategic briefing with bulleted takeaways and market implications.
     - `TUTORIAL`: Step-by-step hands-on implementation guide with code snippets.
3. **Stream Generation**:
   - Click **"Generate Article"**.
   - Watch the live SSE progress stepper: `Scraping Reference Sources` $\rightarrow$ `Extracting Facts (Tier 1)` $\rightarrow$ `Synthesizing Markdown (Tier 2)`.
4. **Interactive Review & Save**:
   - The **Draft Preview Modal** appears.
   - Toggle between **Formatted Preview** and **Raw Markdown** to tweak content before persisting.
   - Click **"Save as AI Draft"** to commit the article to `BlogApp` with `status: "AI_DRAFT"`.
5. **Final Publication**:
   - Head over to **Admin Articles** (`/admin/articles`), review under the `AI_DRAFT` tab, make final edits, and publish.

---

## 📊 Dedicated Observability & Logging

`BlogAI-Service` maintains a dual rotating file logging system in `BlogAI-Service/logs/`:
- **`logs/app.log`**: Standard operational logs, feed ingest metrics, HTTP requests, and errors.
- **`logs/llm_api.log`**: Dedicated structured JSON audit trail capturing model names, exact token usage (`prompt_tokens`, `completion_tokens`, `total_tokens`), latency in seconds, and trimmed input/output previews.

---

## 🔒 Security & Credentials

- All `.env` and `.env.local` files are strictly excluded via root and child [`.gitignore`](file:///.gitignore) rules.
- Service-to-service communication uses internal JWT authentication (`editor@blogplatform.local`), keeping admin credentials completely hidden from client browser DevTools.
- Verified free of secrets with `detect-secrets`.
