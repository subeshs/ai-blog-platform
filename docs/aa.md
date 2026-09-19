# Implementation Plan: Automated AI Research, Synthesis, and Publishing Pipeline (Phase 2)

Phase 1 established a production-grade editorial publication foundation with Next.js 14, FastAPI, JWT auth, and Markdown authoring. 

**Phase 2** expands the platform into an autonomous, AI-augmented publication system capable of ingesting research topics, synthesizing deep-dive technical essays with citations, and queuing them for human editorial review before publishing.

---

## 1. System Architecture

```mermaid
graph TD
    A["External Sources (RSS Feeds, ArXiv, Web URLs)"] -->|Scrape & Extract| B["Scraper Service (BeautifulSoup / Feedparser)"]
    B -->|Clean Text & Metadata| C["AI Research & Synthesis Agent"]
    U["Editor Prompt / Topic Input"] -->|On-Demand Request| C
    
    subgraph AI Synthesis Layer
        C -->|Prompt Engineering & System Persona| D{"LLM (Gemini / OpenAI / Claude)"}
        D -->|Enforce Pydantic JSON Schema| E["Structured Article Object"]
    end
    
    subgraph Data & Editorial Lifecycle
        E -->|Auto-Populate Markdown, Tags, Sources| F[("Database (SQLite / PostgreSQL)")]
        F -->|Initial State| G["Status: DRAFT"]
    end
    
    subgraph Human-in-the-Loop Review
        G --> H["Admin AI Dispatch Studio (/admin/ai)"]
        G -.->|Optional Alert| I["Telegram Bot (Inline Buttons)"]
        H -->|1-Click Review & Edit| J{"Editorial Decision"}
        I -->|Webhook Callback| J
        J -->|Approve| K["Status: PUBLISHED"]
        J -->|Revise| L["Edit in Markdown Composer"]
        J -->|Discard| M["Status: ARCHIVED"]
    end
    
    K --> N["Live Readers (Homepage, Blog, RSS, Sitemap)"]
```

---

## 2. User Review Required

> [!IMPORTANT]
> **Key Architectural Decisions for Phase 2:**
> 1. **LLM Model Provider**:
>    - **Google Gemini** (`gemini-1.5-pro` / `gemini-1.5-flash` via `google-generativeai`) — *Recommended: 1M-2M context window, high speed for analyzing full research papers, low cost*.
>    - **OpenAI** (`gpt-4o` / `o1` via `openai`).
>    - **Anthropic Claude** (`claude-3-5-sonnet`).
>    - **Local / Self-Hosted** (e.g., Ollama with `llama-3.1` or `qwen2.5`).
> 2. **Editorial Approval Channel**:
>    - **In-App Admin AI Studio** (Included by default): Interactive web UI in `/admin/ai` to generate, review, edit, and approve drafts with one click.
>    - **Telegram Bot Notifications** (Optional): A Telegram bot that sends a message to your private channel/chat when an article is drafted, with inline buttons: `[✅ Publish]` | `[✏️ Edit]` | `[❌ Reject]`.

---

## 3. Proposed Changes & Implementation Breakdown

### Component 1: Backend AI & Research Pipeline

#### [NEW] [backend/app/services/ai_service.py](file:///d:/project/BlogApp/backend/app/services/ai_service.py)
- **Model Orchestration**: Integrates with the LLM provider (e.g. Gemini 1.5 Pro / Flash) with streaming and fallback support.
- **Technical Editorial Prompt**: Custom system prompt ensuring the publication's voice:
  - In-depth, analytical technical essays (not generic AI summaries).
  - Clear section hierarchy with Markdown headers (`##`, `###`).
  - Executable, syntax-highlighted code blocks.
  - Formatted mathematical notation (LaTeX notation: `$P(x)$`, `$$\sum...$$`).
  - Primary source citations embedded contextually.
- **Pydantic Structured Schema**:
  ```python
  class GeneratedArticleSchema(BaseModel):
      title: str
      slug: str
      excerpt: str
      content_markdown: str
      category_name: str
      tags: List[str]
      sources: List[SourceItemSchema]
      seo_title: str
      seo_description: str
      suggested_hero_image_prompt: str
  ```

#### [NEW] [backend/app/services/scraper_service.py](file:///d:/project/BlogApp/backend/app/services/scraper_service.py)
- **Web & Paper Extractor**: Extracts clean readable text, publication date, author, and publisher from a target URL (e.g., arXiv paper, engineering blog, documentation).
- **RSS Feed Ingester**: Parses RSS/Atom feeds (e.g. arXiv AI, Hacker News top technical, OpenAI/Google Research feeds) to discover new candidate topics.

#### [NEW] [backend/app/routers/ai_agent.py](file:///d:/project/BlogApp/backend/app/routers/ai_agent.py)
- `POST /api/admin/ai/generate`: Triggers on-demand generation from a user prompt or URL.
- `POST /api/admin/ai/ingest-feed`: Ingests recent items from an RSS feed and queues candidates.
- `GET /api/admin/ai/queue`: Lists pending AI-generated drafts waiting for editorial review.
- `POST /api/admin/ai/queue/{id}/approve`: Approves and publishes the draft.
- `POST /api/admin/ai/queue/{id}/reject`: Discards or archives the draft.

#### [OPTIONAL] [backend/app/services/telegram_service.py](file:///d:/project/BlogApp/backend/app/services/telegram_service.py)
- Sends interactive alert to the editor's Telegram chat with title, excerpt, reading time, and inline buttons (`Publish Now`, `View Draft`).
- Handles webhook callbacks from Telegram button presses to transition article status to `PUBLISHED`.

---

### Component 2: Frontend Editorial AI Studio

#### [NEW] [frontend/src/app/admin/ai/page.tsx](file:///d:/project/BlogApp/frontend/src/app/admin/ai/page.tsx)
- **Interactive AI Dispatch Studio**:
  - **Prompt / Topic Input**: Enter a research topic (e.g., *"Tree-of-thought prompting in reasoning models"*), or paste an arXiv/web URL.
  - **Source Material Uploader**: Option to paste reference notes or links.
  - **Live Generation Stepper**: Visual real-time indicator:
    1. 🔍 Fetching & Analyzing Sources
    2. 🧠 Synthesizing Architecture & Key Takeaways
    3. ✍️ Drafting Technical Markdown & Code
    4. 📑 Attaching Primary Citations & SEO Tags
  - **Instant Review & Editor**: Preview the synthesized draft with Markdown renderer, inspect citations, edit in-place, and click **"Approve & Publish"** or **"Save as Draft"**.

#### [MODIFY] [frontend/src/app/admin/layout.tsx](file:///d:/project/BlogApp/frontend/src/app/admin/layout.tsx)
- Add **"AI Dispatch Studio"** to the sidebar navigation with a `Sparkles` icon.

#### [MODIFY] [frontend/src/lib/api.ts](file:///d:/project/BlogApp/frontend/src/lib/api.ts)
- Add typed API methods for AI generation:
  - `api.admin.ai.generate(payload)`
  - `api.admin.ai.getQueue()`
  - `api.admin.ai.approve(id)`
  - `api.admin.ai.reject(id)`

---

## 4. Verification Plan

### Automated Tests
- Unit tests in `backend/tests/test_ai_service.py`:
  - Mock LLM responses to verify prompt serialization and structured JSON parsing.
  - Test scraper URL extraction with mock HTML.
  - Test article creation with AI-generated sources and tags.
- Run `pytest backend/tests -v`.

### Manual Verification
1. **On-Demand Generation**:
   - Open `/admin/ai`.
   - Submit a technical topic (e.g., *"Memory-efficient attention mechanisms in transformers"*).
   - Verify the generated draft contains valid Markdown, code samples, calculated reading time, and primary sources.
2. **Review & Approval**:
   - Click "Approve & Publish" $\rightarrow$ Verify article immediately appears on the live homepage (`/`) and `/blog/[slug]`.
   - Verify all citation links render properly in the reader view.
