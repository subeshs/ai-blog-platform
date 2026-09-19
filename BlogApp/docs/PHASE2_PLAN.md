# Implementation Plan: Modular AI Content Automation System (Phase 2)

Phase 2 extends the existing blog platform with a **modular, provider-independent AI content automation system**. 

It is built as a standalone service (`BlogAI-Agent`) that interacts with **BlogApp** via its REST APIs without rewriting existing architecture. **Telegram integration is moved to Phase 3**; Phase 2 focuses entirely on an interactive, reliable **command-line workflow**.

---

## 1. System Architecture

```mermaid
graph TD
    subgraph S1["Phase 2: Standalone AI Content System (CLI-First)"]
        A["Web Search / arXiv / RSS Feeds"] -->|SearchProvider| B["Topic Discovery Job (jobs.discover_topics)"]
        B -->|AIProvider.generate_topics| C["10 Scored Topic Suggestions (Status: GENERATED)"]
        U["User Selection: Pick from 10 OR Input Custom Topic"] -->|Select Topic| D["Selected Topic (Status: SELECTED)"]
        D -->|jobs.research_topic| E["Research Agent (Extract Facts, Multi-source)"]
        E -->|Store Facts in Research Table| F["Research Findings & Sources"]
        F -->|jobs.generate_article| G["Article Generation (AIProvider.generate_article)"]
        G -->|Structured Markdown + Citations| H["Save as AI_DRAFT in BlogApp API"]
    end

    subgraph S2["BlogApp Platform (Core)"]
        H -->|POST /api/admin/articles (status: AI_DRAFT)| I[("Database: SQLite / PostgreSQL")]
        I --> J["Editorial Admin Panel (/admin/articles)"]
        J -->|Human Review & Approval| K{Human Decision}
        K -->|Approve & Publish| L["Status: PUBLISHED"]
        K -->|Edit in Composer| M["Revise Markdown"]
        K -->|Discard| N["Status: ARCHIVED"]
    end

    subgraph S3["Phase 3: Telegram Bot (Deferred)"]
        P["Telegram Bot Notifications & 1-Click Approvals"]
    end
```

---

## 2. New Database Models (Inside `BlogAI-Agent`)

`BlogAI-Agent` maintains its own persistent tracking database (SQLite / PostgreSQL) for topic discovery, research logs, and generation audits:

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

## 3. BlogApp Platform Updates

To support the new workflow without breaking existing behavior:
1. **Update `ArticleStatus` Enum** ([`backend/app/models/article.py`](file:///d:/project/BlogApp/backend/app/models/article.py)):
   - Add `AI_DRAFT = "AI_DRAFT"` alongside `DRAFT`, `PUBLISHED`, `ARCHIVED`.
   - The AI agent will submit articles with `status: "AI_DRAFT"`.
2. **Update Frontend Types & Filters** ([`frontend/src/types/index.ts`](file:///d:/project/BlogApp/frontend/src/types/index.ts) & [`frontend/src/app/admin/articles/page.tsx`](file:///d:/project/BlogApp/frontend/src/app/admin/articles/page.tsx)):
   - Add `'AI_DRAFT'` to `ArticleStatus` type and add an **"AI Drafts"** filter pill in the admin articles table.
3. **Zero Auto-Publish Rule**:
   - The AI agent will **never** set `status: "PUBLISHED"`.
   - Human approval via the admin dashboard (or Phase 3 Telegram bot) is strictly required to transition `AI_DRAFT` $\rightarrow$ `PUBLISHED`.

---

## 4. Modular Provider Abstractions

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

### B. `SearchProvider` Interface
Abstract base class for web search and feed discovery:
```python
class SearchProvider(ABC):
    @abstractmethod
    async def search(self, query: str, num_results: int = 5) -> List[Dict[str, Any]]:
        """Search the web for relevant stories or research papers."""
        pass
```
Implementations:
- **`DuckDuckGoSearchProvider`** (Zero API key required)
- **`TavilySearchProvider`** / **`SerperSearchProvider`** (Specialized AI search)
- **`ArxivFeedProvider`** & **`RSSFeedProvider`** (Curated engineering blogs)

Configured via:
```env
SEARCH_PROVIDER=duckduckgo # or tavily, serper, rss
```

---

## 5. Research Agent Specification

The research workflow guarantees editorial integrity:
1. **Multi-Source Ingestion**: Gathers content from at least 2–4 independent sources.
2. **Reliability Ranking**: Prefers peer-reviewed papers, official engineering blogs, and primary documentation over aggregated blog spam.
3. **Fact Extraction**: Extracts bulleted concrete facts, performance metrics, architecture diagrams, and release dates into the `Research` table.
4. **Contradiction Identification**: Flags if different sources report conflicting numbers or claims.
5. **Anti-Plagiarism & Original Synthesis**: Strictly prohibits verbatim copying. The LLM is instructed to synthesize original analytical prose while retaining formal source attributions (`Source` records with URL, title, publisher).

---

## 6. Article Generation Structure & Styling

The generated article returns a strict structured schema:
- `title`: Compelling, editorial-grade headline.
- `slug`: URL-friendly slug.
- `excerpt`: 2–3 sentence executive summary.
- `content_markdown`: Clean, deep-dive Markdown body.
  - Structure (flexible to topic):
    - Introduction (Hook & Problem Statement)
    - `## Architectural Breakdown / Core Mechanism`
    - `## Technical Implementation / Code Snippets`
    - `## Analysis & Trade-offs`
    - `## What Happens Next / Future Outlook`
    - `## Conclusion`
- `category`: Matches one of BlogApp's categories (*Artificial Intelligence*, *Systems Architecture*, *Cognitive Science*, *Future of Computing*).
- `tags`: 3–6 relevant topic tags.
- `seo_title`: Under 60 characters.
- `seo_description`: Under 160 characters.
- `hero_image_prompt`: Detailed visual prompt for generating hero photography.
- `sources`: Array of `{title, publisher, url, published_at}`.

---

## 7. Interactive CLI Workflow & Job Abstraction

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
- Searches the web and RSS feeds for trending stories.
- Deduplicates against existing `BlogApp` articles.
- Evaluates relevance and generates **10 topic suggestions**.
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

## 8. Structured Logging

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

## 9. Verification Plan

### Automated Tests
- `tests/test_provider_abstraction.py`: Tests that changing `AI_PROVIDER` properly instantiates the provider interface.
- `tests/test_topic_discovery.py`: Tests duplicate removal, relevance scoring, and generation of 10 structured topics.
- `tests/test_research_agent.py`: Tests fact extraction and multi-source parsing.
- `tests/test_article_generation.py`: Tests structured JSON schema validation and Markdown output.
- `tests/test_blog_api_client.py`: Tests posting an article to `BlogApp` with `status: "AI_DRAFT"`.

### Manual End-to-End Verification
1. Run `python -m jobs.discover_topics` $\rightarrow$ Verify 10 scored topics are displayed.
2. Select a topic (or input a custom topic).
3. Run research & generation $\rightarrow$ Verify `GenerationJob` logs completion and article is generated with Markdown, code blocks, and sources.
4. Open `BlogApp` Admin at [http://localhost:3000/admin/articles](http://localhost:3000/admin/articles) $\rightarrow$ Verify the new draft appears with status `AI_DRAFT`.
5. Review the draft in `BlogApp` and click "Publish" $\rightarrow$ Verify it goes live on the blog.
