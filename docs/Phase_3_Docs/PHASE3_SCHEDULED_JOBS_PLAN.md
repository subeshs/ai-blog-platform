# 📅 Phase 3: Autonomous Scheduled Jobs, Scheduler Abstraction & Telegram Bot Integration

This document outlines the complete architectural design and implementation plan for **Phase 3**: introducing a provider-agnostic, zero-cost **Scheduled Jobs System** embedded inside **`BlogAI-Service`**, featuring complete frontend editorial control, manual CLI execution, and **Telegram Bot notification & publishing readiness**.

---

## 🎯 Phase 3 Objectives

1. **Zero Extra Hosting Costs ($0)**:
   - Runs embedded inside `BlogAI-Service`'s existing FastAPI process.
   - Tailored for free/budget hosting tiers (Render, Railway, Fly.io, Koyeb, or a $3–$5/mo VPS) without requiring an extra container, paid cron add-on, or third-party orchestrator.
2. **Total User Control**:
   - **Frontend UI (`/admin/ai`)**:
     - **ON/OFF Switch**: Toggle autonomous discovery on or off at will.
     - **Custom Frequency**: Choose any interval (e.g., 30m, 1h, 3h, 6h, 12h, 24h).
     - **Database-Backed Keywords**: Manage tracked topics stored in `agent.db`.
     - **"Run Now" Button**: Trigger an immediate out-of-band discovery run.
   - **Manual CLI Mode**:
     - Run any job directly from the terminal anytime (`python -m jobs.discover_topics --query "..."`).
3. **Telegram Bot Integration & Automated Alerts**:
   - Event-driven hooks in jobs to alert editors when high-scoring topics are discovered ($\ge 85$).
   - Automated alerts when AI drafts are generated, complete with preview links and reading time.
   - Pre-wired architecture for future two-way Telegram commands (`/generate <topic>`, `/publish <id>`).
4. **Decoupled Architecture**:
   - Job business logic is completely isolated into `BlogAI-Service/jobs/`, independent of any specific hosting provider or cron daemon.

---

## 🏗️ System Architecture

```mermaid
sequenceDiagram
    autonumber
    actor Editor as Editorial Studio (/admin/ai)
    actor Telegram as Telegram Bot / Channel
    participant API as BlogAI-Service (:8001)
    participant DB as agent.db (scheduler_config)
    participant Engine as SchedulerEngine (In-Process)
    participant Jobs as jobs/discover_topics.py
    participant Notifier as NotificationService (Telegram)

    Note over Editor,DB: 1. Frontend Configuration
    Editor->>API: POST /api/scheduler/config { is_enabled: true, interval_minutes: 180, keywords: [...] }
    API->>DB: Save config to scheduler_config table
    API->>Engine: Reschedule timer (every 180 mins)
    API-->>Editor: 200 OK

    Note over Engine,Telegram: 2. Scheduled Run & Notification
    loop Every interval_minutes
        Engine->>Jobs: Execute discover_topics.run()
        Jobs->>API: Ingest live feeds across saved keywords & rank (0-100)
        Jobs->>DB: Update cached_topics, last_run_at, next_run_at
        Jobs->>Notifier: notify_topics_discovered(top_topics)
        opt Telegram Configured
            Notifier->>Telegram: Send Alert: Top trending topics discovered!
        end
    end

    Note over Editor,Telegram: 3. Article Synthesis & Draft Alert
    Editor->>Jobs: Generate Article (CLI or Scheduled)
    Jobs->>Notifier: notify_article_drafted(article)
    opt Telegram Configured
        Notifier->>Telegram: Send Alert: AI Draft Ready with Preview link!
    end
```

---

## 📂 Proposed Directory Layout

```
BlogAI-Service/
├── jobs/
│   ├── __init__.py
│   ├── base.py                   # BaseJob abstract class with event hooks & CLI parser
│   ├── runner.py                 # Universal CLI runner: python -m jobs.runner <job_name>
│   ├── discover_topics.py        # Multi-keyword discovery & ranking (CLI + Scheduled + Alert)
│   ├── research_topic.py         # Scraping & fact extraction (CLI + Scheduled)
│   └── generate_article.py       # Synthesis & draft creation (CLI + Scheduled + Alert)
│
├── app/
│   ├── models/
│   │   └── scheduler.py          # SchedulerConfig model in agent.db
│   ├── routers/
│   │   └── scheduler.py          # REST endpoints for UI control (/api/scheduler/*)
│   ├── scheduler/
│   │   ├── __init__.py
│   │   ├── engine.py             # In-process async timer engine (APScheduler / asyncio)
│   │   └── manager.py            # Syncs DB config with running scheduler engine
│   ├── services/
│   │   └── notification_service.py # Pluggable Telegram & webhook notifier
│   └── main.py                   # Wires scheduler startup/shutdown into FastAPI lifespan
```

---

## 🔧 Detailed Component Specifications

### 1. Database Model (`app/models/scheduler.py`)
Persists scheduler configuration in `agent.db`:
```python
class SchedulerConfig(Base):
    __tablename__ = "scheduler_config"

    id = Column(Integer, primary_key=True, default=1)
    is_enabled = Column(Boolean, default=False)          # Starts OFF until editor toggles it
    interval_minutes = Column(Integer, default=360)      # Default: 6 hours (configurable)
    keywords = Column(Text, default='["trending", "Artificial Intelligence", "Clean Energy", "Quantum Computing"]')
    last_run_at = Column(DateTime, nullable=True)
    next_run_at = Column(DateTime, nullable=True)
    last_status = Column(String(50), default="IDLE")     # SUCCESS, FAILED, RUNNING, IDLE
```

---

### 2. Telegram Notification Service (`app/services/notification_service.py`)
- Reads optional configuration from `.env`:
  - `TELEGRAM_BOT_TOKEN`: Bot token from @BotFather.
  - `TELEGRAM_CHAT_ID`: Channel ID or Admin user chat ID.
  - `NOTIFY_ON_DISCOVERY`: `true/false` (default: `true`).
  - `NOTIFY_ON_DRAFT`: `true/false` (default: `true`).
- Methods:
  - `send_message(text: str, parse_mode: str = "Markdown")`: Dispatches async message via Telegram HTTP Bot API.
  - `notify_topics_discovered(topics: List[dict])`: Formats top-ranked topics with score badges, sources, and links.
  - `notify_article_drafted(article: dict)`: Formats new draft title, excerpt, reading time, and direct link to `/admin/articles`.
- **Graceful Degradation**: If Telegram keys are empty, it simply logs the event and continues without any error.

---

### 3. Modular Jobs (`BlogAI-Service/jobs/`)

#### A. `jobs/base.py`
- `BaseJob` (ABC):
  - `name: str`
  - `description: str`
  - `async def run(**kwargs) -> JobResult`
  - `async def on_success(result: JobResult)`: Dispatches to `notification_service`.
  - `classmethod cli()`: Standard CLI parser with `--query`, `--limit`, `--notify`, etc.

#### B. `jobs/discover_topics.py`
- **CLI Mode**:
  ```bash
  python -m jobs.discover_topics --query "Clean Energy" --limit 10
  ```
- **Scheduled Mode**:
  - Reads active keywords from `agent.db` (`scheduler_config`).
  - Iterates through keywords, aggregates live topics across Google News, Hacker News, arXiv, and Frontier RSS.
  - Deduplicates against `BlogApp` articles and persists the top-ranked topics into `agent.db`.
  - Updates `last_run_at`, `next_run_at`, and `last_status="SUCCESS"`.
  - Sends a Telegram alert if top topics score $\ge 85$.

#### C. `jobs/research_topic.py`
- Scrapes reference URLs and runs Tier 1 Fact Extraction:
  ```bash
  python -m jobs.research_topic --topic "Quantum Error Mitigation" --urls "https://..."
  ```

#### D. `jobs/generate_article.py`
- Runs end-to-end synthesis and commits an `AI_DRAFT` to `BlogApp`:
  ```bash
  python -m jobs.generate_article --topic "Future of Fusion Energy" --tone "DEEP_DIVE" --auto-save
  ```
- Sends a Telegram alert with the draft excerpt and review link.

#### E. `jobs/runner.py`
Universal dispatcher for running any job by name:
```bash
python -m jobs.runner discover_topics --query "Robotics"
python -m jobs.runner generate_article --topic "Solid State Batteries"
```

---

### 4. In-Process Scheduler Engine (`app/scheduler/`)
- **`app/scheduler/engine.py`**:
  - Encapsulates scheduling using `APScheduler` (`AsyncIOScheduler`) or native `asyncio` task loop.
  - Supports dynamic rescheduling without restarting the server:
    - `start()`: Initializes and starts the background timer.
    - `reschedule(interval_minutes: int)`: Dynamically changes frequency.
    - `pause()` / `resume()`: Controlled via the frontend ON/OFF switch.
    - `trigger_now()`: Immediately runs the job in the background.
- **`app/scheduler/manager.py`**:
  - Loads `SchedulerConfig` from `agent.db` on server startup.
  - If `is_enabled == True`, activates the timer. If `False`, remains idle.

---

### 5. REST Endpoints (`app/routers/scheduler.py`)
- `GET /api/scheduler/config`: Return current config (`is_enabled`, `interval_minutes`, `keywords`, `last_run_at`, `next_run_at`, `last_status`).
- `POST /api/scheduler/toggle`: Toggle ON/OFF state.
- `POST /api/scheduler/config`: Update `interval_minutes` and `keywords` list.
- `POST /api/scheduler/trigger`: Trigger an immediate discovery run out-of-band ("Run Now").

---

### 6. Frontend UI (`BlogApp/frontend/src/app/admin/ai/page.tsx`)
Add an **Autonomous Discovery Scheduler** card right above the topic feed in the AI Studio:
- **Toggle Switch**: Large switch (Emerald when active, Zinc when paused).
- **Frequency Selector**: Dropdown options (`30m`, `1h`, `3h`, `6h`, `12h`, `24h`).
- **Keywords Chip Editor**: View/add/remove tracked keywords.
- **Run Now Button**: Manual trigger with spinner feedback.
- **Status Badges**: Shows last run time, next run countdown, and status (`SUCCESS` / `IDLE`).
- **Telegram Indicator**: Badge indicating if Telegram alerts are active.

---

## 📋 Implementation Checklist for Phase 3

- [ ] Add `apscheduler>=3.10.4` to `BlogAI-Service/requirements.txt`.
- [ ] Create `BlogAI-Service/app/models/scheduler.py` (`SchedulerConfig`).
- [ ] Create `BlogAI-Service/app/services/notification_service.py` (Telegram bot integration).
- [ ] Create `BlogAI-Service/app/scheduler/engine.py` & `manager.py`.
- [ ] Create `BlogAI-Service/app/routers/scheduler.py` & wire into `main.py`.
- [ ] Create `BlogAI-Service/jobs/`:
  - [ ] `jobs/base.py`
  - [ ] `jobs/runner.py`
  - [ ] `jobs/discover_topics.py`
  - [ ] `jobs/research_topic.py`
  - [ ] `jobs/generate_article.py`
- [ ] Update `BlogApp/frontend/src/app/admin/ai/page.tsx` with the Scheduler Control Card.
- [ ] Add unit tests in `BlogAI-Service/tests/test_scheduler.py`.
- [ ] Update documentation in `README.md` and `BlogAI-Service/README.md`.

---

## 🧪 Verification & Acceptance Criteria

1. **CLI Execution**:
   - `python -m jobs.discover_topics --query "Clean Energy"` executes successfully and updates `agent.db`.
   - `python -m jobs.runner discover_topics` executes without error.
2. **Frontend Controls**:
   - Flipping the ON/OFF switch in `/admin/ai` updates the database state and starts/pauses the in-process timer.
   - Changing the interval (e.g. 1 hour) reschedules the timer without server restart.
   - Clicking "Run Now" triggers discovery immediately.
3. **Telegram Notifications**:
   - When `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are provided in `.env`, discovery alerts and draft alerts are delivered to Telegram.
   - When keys are omitted, the service functions normally without crashes or warnings.
