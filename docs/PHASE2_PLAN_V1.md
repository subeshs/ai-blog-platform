# Implementation Plan: Automated AI Research, Synthesis, and Publishing Pipeline (Phase 2 - Version 1)

> **Document Status**: Archived Plan (Version 1)  
> **Approach**: In-App AI Dispatch Studio (`/admin/ai`) + Integrated Scraper & Telegram Bot inside `BlogApp`.

---

## 1. System Architecture (Version 1)

```mermaid
graph TD
    A["External Sources: RSS Feeds, ArXiv, Web URLs"] -->|"Scrape and Extract"| B["Scraper Service: BeautifulSoup / Feedparser"]
    B -->|"Clean Text and Metadata"| C["AI Research and Synthesis Agent"]
    U["Editor Prompt / Topic Input"] -->|"On-Demand Request"| C
    
    subgraph S1["AI Synthesis Layer"]
        C -->|"Prompt Engineering and System Persona"| D{"LLM: Gemini / OpenAI / Claude"}
        D -->|"Enforce Pydantic JSON Schema"| E["Structured Article Object"]
    end
    
    subgraph S2["Data and Editorial Lifecycle"]
        E -->|"Auto-Populate Markdown, Tags, Sources"| F[("Database: SQLite / PostgreSQL")]
        F -->|"Initial State"| G["Status: DRAFT"]
    end
    
    subgraph S3["Human-in-the-Loop Review"]
        G --> H["Admin AI Dispatch Studio: /admin/ai"]
        G -.->|"Optional Alert"| I["Telegram Bot: Inline Buttons"]
        H -->|"1-Click Review and Edit"| J{"Editorial Decision"}
        I -->|"Webhook Callback"| J
        J -->|"Approve"| K["Status: PUBLISHED"]
        J -->|"Revise"| L["Edit in Markdown Composer"]
        J -->|"Discard"| M["Status: ARCHIVED"]
    end
    
    K --> N["Live Readers: Homepage, Blog, RSS, Sitemap"]
```

---

## 2. Architectural Decisions (Version 1)

1. **LLM Provider**:
   - **Google Gemini** (`gemini-1.5-pro` / `gemini-1.5-flash` via `google-generativeai`)
   - **OpenAI** (`gpt-4o` / `o1` via `openai`)
   - **Anthropic Claude** (`claude-3-5-sonnet`)
   - **Local / Self-Hosted** (Ollama with `llama-3.1` or `mistral`)
2. **Editorial Approval Channel**:
   - **In-App Admin AI Studio**: Interactive web UI in `/admin/ai` to generate, review, edit, and approve drafts with one click.
   - **Telegram Bot Notifications**: Interactive mobile push notification with inline buttons: `[✅ Publish]` | `[✏️ Edit]` | `[❌ Reject]`.

---

## 3. Proposed Changes (Version 1)

### Component 1: Backend AI & Research Pipeline
- **`backend/app/services/ai_service.py`**: Model orchestration and structured schema output (`title`, `slug`, `excerpt`, `content_markdown`, `category_id`, `tag_names`, `sources`, `seo_title`, `seo_description`).
- **`backend/app/services/scraper_service.py`**: Web and paper text extractor and RSS feed ingester.
- **`backend/app/routers/ai_agent.py`**:
  - `POST /api/admin/ai/generate`: Triggers on-demand generation from a user prompt or URL.
  - `POST /api/admin/ai/ingest-feed`: Ingests recent items from an RSS feed and queues candidates.
  - `GET /api/admin/ai/queue`: Lists pending AI-generated drafts waiting for editorial review.
  - `POST /api/admin/ai/queue/{id}/approve`: Approves and publishes the draft.
  - `POST /api/admin/ai/queue/{id}/reject`: Discards or archives the draft.
- **`backend/app/services/telegram_service.py`**: Telegram bot alerts with inline buttons and webhook callbacks.

### Component 2: Frontend Editorial AI Studio
- **`frontend/src/app/admin/ai/page.tsx`**: Web studio with topic input, arXiv URL ingestion, real-time generation stepper, and instant split-pane editor.
- **`frontend/src/app/admin/layout.tsx`**: Adds "AI Dispatch Studio" link to sidebar with a `Sparkles` icon.
- **`frontend/src/lib/api.ts`**: Typed API client methods for AI generation and queue management.

---

## 4. Verification Plan (Version 1)
- Unit tests in `backend/tests/test_ai_service.py` with mock LLM responses.
- Manual verification of on-demand generation in `/admin/ai` and approval publishing to the live blog.
