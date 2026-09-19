# Implementation Plan: In-App AI Content Studio & Research Pipeline (Phase 2 - Version 3)

> **Document Status**: Current Working Plan (Version 3)  
> **Approach**: In-App Web AI Studio (`/admin/ai`) + Multi-Source Ingestion (arXiv, Hacker News, Frontier Blogs) + 0–100 Scoring Algorithm + BeautifulSoup/httpx Scraper + Provider Abstraction + Zero Auto-Publish (`AI_DRAFT`). (CLI deprecated in favor of Web Studio; Telegram Bot deferred to Phase 3).

---

## 1. System Architecture (Version 3)

```mermaid
graph TD
    subgraph S1["Multi-Source Ingestion & Discovery Layer"]
        A1["arXiv API: cs.AI and cs.LG"] -->|"Ingest Preprints"| B["Discovery Engine"]
        A2["Hacker News API: Score > 100"] -->|"Ingest Top Stories"| B
        A3["Frontier Blogs: DeepMind, OpenAI, Anthropic"] -->|"Ingest RSS"| B
        B -->|"Scoring Algorithm (0-100) & Deduplication"| C["10 Scored Topic Suggestions"]
    end

    subgraph S2["In-App AI Dispatch Studio: /admin/ai"]
        C --> D["Topic Grid (Scores, Badges, One-Click Generate)"]
        U["Custom Input: Topic Prompt or Paper/Article URL"] --> E["On-Demand Synthesis Form"]
        D --> F["Live Generation Stepper"]
        E --> F
    end

    subgraph S3["Research & Synthesis Engine"]
        F --> G["Scraper Service (httpx + BeautifulSoup)"]
        G -->|"Extract Clean Text, Code, Citations"| H["Research Agent"]
        H -->|"AIProvider: Gemini / OpenAI / Claude"| I["Markdown Article Synthesis"]
        I -->|"Save with status AI_DRAFT"| J[("Database: SQLite / PostgreSQL")]
    end

    subgraph S4["Editorial Review & Publishing"]
        J --> K["One-Click Transition to Markdown Composer (/admin/articles/id/edit)"]
        K --> L{"Human Editorial Decision"}
        L -->|"Approve & Publish"| M["Status: PUBLISHED"]
        L -->|"Edit in Composer"| N["Revise Markdown"]
        L -->|"Discard"| O["Status: ARCHIVED"]
    end

    subgraph S5["Phase 3: Telegram Bot (Deferred)"]
        P["Telegram Bot Notifications and Mobile Approvals"]
    end
```

---

## 2. Key Enhancements in Version 3

| Feature | Version 1 (Archived) | Version 2 (Archived) | Version 3 (Current) |
| :--- | :--- | :--- | :--- |
| **Primary Interface** | Monolithic `/admin/ai` (basic) | Terminal CLI (`python -m jobs.*`) | **Full In-App `/admin/ai` Web Studio** with live stepper & card grid |
| **Topic Ingestion** | Generic scraper / 1 topic | arXiv, HN, Blogs (CLI-only) | **arXiv (`cs.AI`/`cs.LG`), Hacker News (`score > 100`), Frontier Blogs** displayed in Web Studio |
| **Topic Selection** | Single topic input | Terminal number input [1-10] | **Visual Card Grid** with scores, categories, and 1-click buttons + Custom URL/prompt bar |
| **Content Scraping** | Basic scraper | `httpx` + `BeautifulSoup` (CLI) | **`httpx` + `BeautifulSoup`** with citation extraction and code preservation |
| **Workflow Friction** | Moderate | High (switching between CLI and browser) | **Zero Friction**: 1-click from generation $\rightarrow$ Markdown Composer review |
| **Safety** | Created as generic `DRAFT` | Explicit `AI_DRAFT` | **Strict Zero Auto-Publish Rule**: Saved as `AI_DRAFT` requiring human approval |
| **Telegram Bot** | Included in Phase 2 | Deferred to Phase 3 | **Deferred to Phase 3** |

---

## 3. Frontend: In-App AI Dispatch Studio (`/admin/ai`)

A dedicated command center built into the Next.js 14 editorial admin:

### A. Route: `/admin/ai`
1. **Header & Discovery Controls**:
   - **"Refresh Discovered Topics"** button: Triggers on-demand ingestion and scoring across arXiv, HN, and Frontier blogs.
   - Status badge showing last discovery timestamp and total candidates evaluated.
2. **Top Bar: Custom Topic & URL Ingestor**:
   - Clean input bar: *"Paste an arXiv URL, blog link, or custom topic prompt..."*
   - Category selector dropdown (*Artificial Intelligence*, *Systems Architecture*, *Cognitive Science*, *Future of Computing*).
   - **"Synthesize Article"** button.
3. **Card Grid: 10 Scored Topic Suggestions**:
   - 10 cards displayed with:
     - **Relevance Score Pill**: e.g., `Score: 94/100` (green/amber indicator).
     - **Category Badge**: e.g., `Artificial Intelligence`.
     - **Source Attribution**: e.g., `arXiv:2409.xxxxx`, `Hacker News (Score: 245)`, or `DeepMind Research`.
     - **Executive Summary**: 2-sentence rationale on why this topic matters right now.
     - **"Generate Article"** action button.
4. **Live Progress Stepper (Visual Feedback during 20–40s generation)**:
   - Step 1: 🔍 *Ingesting and scraping source materials (BeautifulSoup + httpx)*
   - Step 2: 🧠 *Extracting factual claims, metrics, and architecture trade-offs*
   - Step 3: ✍️ *Synthesizing technical Markdown, code snippets, and citations*
   - Step 4: ✅ *Saved as `AI_DRAFT` in database*
5. **Direct Transition to Markdown Composer**:
   - When complete, automatically presents a preview modal with a button: **"Open in Markdown Editor"** $\rightarrow$ navigates straight to `/admin/articles/[id]/edit` for human review, editing, and publishing.

---

## 4. Backend Architecture & API Endpoints

All AI capabilities are modularized in `backend/app/services/` and exposed via authenticated admin routes in `backend/app/routers/admin_ai.py`:

### A. Endpoints:
- **`GET /api/admin/ai/topics`**:
  - Returns the 10 scored topics from the persistent topic store.
- **`POST /api/admin/ai/discover`**:
  - Runs the multi-source ingestion pipeline:
    - arXiv (`cs.AI`, `cs.LG`)
    - Hacker News (`score > 100`)
    - Frontier Tech Blogs (DeepMind, OpenAI, Anthropic)
  - Scores candidates (0–100 pts) based on category alignment, technical depth, and deduplication against existing `BlogApp` dispatches.
  - Persists and returns top 10 topics.
- **`POST /api/admin/ai/generate`**:
  - Accepts `{ topic_id: int }` OR `{ custom_topic: str, url: Optional[str], category_id: Optional[int] }`.
  - Scrapes sources using `httpx` + `BeautifulSoup`.
  - Calls `AIProvider.generate_article()` to synthesize structured Markdown with code blocks and citations.
  - Saves article with `status: ArticleStatus.AI_DRAFT`.
  - Returns the created `Article` response (id, title, slug, excerpt, status).

---

## 5. Multi-Source Ingestion & Scoring Algorithm

### A. Ingestion Sources
1. **arXiv API (`cs.AI` & `cs.LG`)**:
   - Queries recent preprints in Artificial Intelligence and Machine Learning.
   - Extracts paper title, abstract, authors, and direct PDF/abs links.
2. **Hacker News API (`firebaseio.com/v0`)**:
   - Ingests `topstories` and `beststories`.
   - Filters strictly for items with **`score > 100`** and technical relevance.
3. **Frontier Tech Blogs & Research RSS**:
   - **DeepMind Research**: `deepmind.google/blog/rss.xml`
   - **OpenAI Research / News**: `openai.com/news/rss.xml`
   - **Anthropic Research**: RSS/Atom feed.

### B. Scoring Algorithm (0–100 Points)
- **Category Alignment (0–40 pts)**: Relevance to BlogApp's 4 core categories.
- **Technical Depth & Novelty (0–40 pts)**: Prefers papers, architectural breakthroughs, and technical benchmarks over commercial press releases.
- **Deduplication against BlogApp Dispatches (0–20 pts)**:
  - Compares semantic/title similarity against all existing articles in `blog.db`.
  - Penalizes or discards duplicate topics.

---

## 6. Content Extraction & Web Scraping Engine

Built on **`httpx`** and **`BeautifulSoup` (BS4)**:
- **Async HTTP Client (`httpx.AsyncClient`)**:
  - Browser-like User-Agent, timeout protection, and retry logic.
- **Clean Content Extraction (`BeautifulSoup`)**:
  - Strips ads, navigation, headers, footers, and tracking scripts.
  - Extracts clean article body text, code snippets, and blockquotes.
  - Extracts metadata: publication date, author, publisher name, canonical URL, and primary citations.

---

## 7. Provider Abstraction

### Base `AIProvider`:
```python
class AIProvider(ABC):
    @abstractmethod
    async def generate_topics(self, candidate_stories: List[Dict], categories: List[str]) -> List[Dict]:
        pass

    @abstractmethod
    async def research_topic(self, topic_title: str, source_contents: List[Dict]) -> Dict:
        pass

    @abstractmethod
    async def generate_article(self, topic: Dict, research: List[Dict], categories: List[str]) -> Dict:
        pass
```
Implementations:
- **`GeminiProvider`** (`google-generativeai` / `google-genai`)
- **`OpenAIProvider`** (`openai`)
- **`ClaudeProvider`** (`anthropic`)
- **`OllamaProvider`** (Local models via HTTP)

---

## 8. BlogApp Core Updates

1. **`backend/app/models/article.py`**:
   - Add `AI_DRAFT = "AI_DRAFT"` to `ArticleStatus` enum.
2. **`frontend/src/types/index.ts`**:
   - Add `'AI_DRAFT'` to `ArticleStatus` union type.
3. **`frontend/src/app/admin/articles/page.tsx`**:
   - Add **"AI Drafts"** filter badge in the article management table.
4. **`frontend/src/app/admin/layout.tsx`**:
   - Add **"AI Studio"** link to sidebar navigation with a `Sparkles` icon.

---

## 9. Verification Plan (Version 3)

### Automated Tests
- `backend/tests/test_ingestion_sources.py`: Tests arXiv, Hacker News, and RSS parsers with mock feeds.
- `backend/tests/test_scraper.py`: Tests `httpx` + `BeautifulSoup` content cleaner and citation extractor.
- `backend/tests/test_topic_scoring.py`: Tests 0–100 scoring, category alignment, and deduplication against existing database articles.
- `backend/tests/test_admin_ai_router.py`: Tests `GET /api/admin/ai/topics`, `POST /api/admin/ai/discover`, and `POST /api/admin/ai/generate`.
- `backend/tests/test_ai_provider.py`: Tests provider abstraction with mock responses.

### Manual End-to-End Verification
1. Open [http://localhost:3000/admin/ai](http://localhost:3000/admin/ai) $\rightarrow$ Verify "AI Studio" navigation item and page render.
2. Click "Refresh Discovered Topics" $\rightarrow$ Verify 10 scored topic cards appear with arXiv/HN/Blog attributions and score badges.
3. Click "Generate Article" on one topic $\rightarrow$ Verify live progress stepper displays stages.
4. Verify generation finishes, draft is saved with status `AI_DRAFT`, and "Open in Markdown Editor" button appears.
5. Click button $\rightarrow$ Verify editor loads the Markdown content with citations, and review/publish flow works cleanly.
