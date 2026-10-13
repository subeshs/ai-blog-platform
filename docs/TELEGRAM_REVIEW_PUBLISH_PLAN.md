# 🤖 Telegram Editorial Review & 1-Click Publishing System
## Implementation Plan & Architecture Specification

---

## 1. Executive Summary & Objective

The goal of this system is to bridge the autonomous AI content synthesis pipeline directly with the human editor on **Telegram**. Instead of forcing an editor to constantly log into the web dashboard to inspect newly synthesized drafts, the system pushes an **interactive review card** to Telegram. 

With **one tap** on `[ ✅ Approve & Publish ]`:
1. The article is verified and updated to `status="PUBLISHED"` in [BlogApp/backend](file:///d:/project/Blog/BlogApp/backend).
2. The Telegram message updates in-place with a live publication badge and direct public URL.
3. The admin audit trail records the publication event.
4. If the editor prefers changes or dismissal, they can tap `[ 🌐 Preview on Web ]` or `[ ❌ Reject / Archive ]`.

```mermaid
sequenceDiagram
    autonumber
    participant AI as BlogAI-Service (Agent)
    participant Core as BlogApp (Backend API)
    participant TG as Telegram Bot API
    participant User as Human Editor (Mobile / Desktop)

    AI->>Core: 1. Save synthesized article (status='AI_DRAFT')
    Core-->>AI: Returns created article (id, slug, title)
    AI->>TG: 2. Send Rich Review Card with Inline Keyboard
    TG-->>User: 3. Displays notification with Hero Image & Action Buttons
    
    alt User clicks [ ✅ Approve & Publish ]
        User->>TG: Taps button (callback: publish:42)
        TG->>AI: Delivers callback_query to Long-Polling Daemon
        AI->>AI: Verifies sender Telegram user/chat ID against whitelist
        AI->>Core: PUT /admin/articles/42 (status='PUBLISHED')
        Core-->>AI: Updated article with published_at timestamp
        AI->>TG: answerCallbackQuery ("Article published live! 🎉")
        AI->>TG: editMessageText (Replaces card with LIVE confirmation + direct link)
    else User clicks [ ❌ Reject / Archive ]
        User->>TG: Taps button (callback: archive:42)
        TG->>AI: Delivers callback_query (archive:42)
        AI->>Core: PUT /admin/articles/42 (status='ARCHIVED')
        AI->>TG: editMessageText (Updated to "Archived / Dismissed")
    end
```

---

## 2. Architecture & Components

### 2.1 Component Breakdown

1. **Telegram Notification Dispatcher (`app/services/notification_service.py`)**:
   - Upgraded to send structured messages and photos with **Telegram InlineKeyboardMarkup**.
   - Formats draft metadata: Title, Excerpt, Category, Estimated Reading Time, Suggested Tags, and Hero Image preview.

2. **Telegram Polling & Command Daemon (`app/services/telegram_bot_service.py`)**:
   - Runs an asynchronous **Long-Polling** loop (`getUpdates`) inside [BlogAI-Service](file:///d:/project/Blog/BlogAI-Service) during FastAPI application lifespan.
   - **Why Long-Polling?** Unlike Webhooks, Long-Polling requires **zero public URLs**, **no ngrok or tunneling**, and **no SSL certificate configuration**. It works flawlessly on localhost, behind NAT, and in production.
   - Dispatches incoming commands (`/start`, `/pending`, `/publish <id>`, `/stats`) and button clicks (`callback_query`).

3. **Backend Client Extensions (`app/client/blog_client.py`)**:
   - `publish_article(article_id: int) -> dict`: Calls `PUT /admin/articles/{id}` with `status="PUBLISHED"`.
   - `archive_article(article_id: int) -> dict`: Calls `PUT /admin/articles/{id}` with `status="ARCHIVED"`.
   - `get_pending_drafts(limit: int = 5) -> list[dict]`: Queries `GET /admin/articles?status=AI_DRAFT`.
   - `get_article(article_id: int) -> dict`: Fetches complete article details.

4. **Integration Hooks (Triggers)**:
   - **Automatic Trigger**: In [jobs/generate_article.py](file:///d:/project/Blog/BlogAI-Service/jobs/generate_article.py) or scheduler when an article is autonomously drafted.
   - **Studio Trigger**: In [app/routers/agent.py](file:///d:/project/Blog/BlogAI-Service/app/routers/agent.py) when a user saves a draft or runs the pipeline with `auto_save=True`.
   - **On-Demand Dispatch**: Added endpoint `POST /api/telegram/send-review/{article_id}` to allow re-sending any draft to Telegram at any time.

---

## 3. Interactive Review Card Specification

### 3.1 Message Visual Layout in Telegram

When a new draft is generated, the bot delivers:

```
📰 EDITORIAL REVIEW REQUIRED
━━━━━━━━━━━━━━━━━━━━━━━━━━
📝 Title: Next-Gen Autonomous AI Agents in Enterprise
📂 Category: Technology  |  ⏱️ 4 min read
🏷️ Tags: #AI #Autonomous #Tech #Enterprise

📖 Excerpt:
> Modern multi-tiered AI architectures are transforming workflow automation by bridging discovery, fact-checking, and structured generation...

🖼️ Hero Image: Ready & Cached
🔒 Current Status: AI_DRAFT
━━━━━━━━━━━━━━━━━━━━━━━━━━
👇 Choose an editorial action:
```

### 3.2 Inline Keyboard Buttons

```
┌───────────────────────────────────────────────┐
│              [ ✅ Approve & Publish ]          │
├───────────────────────┬───────────────────────┤
│   [ 🌐 Web Preview ]   │  [ ❌ Reject/Archive ] │
└───────────────────────┴───────────────────────┘
```

- **`[ ✅ Approve & Publish ]`**: `callback_data="publish:{article_id}"`
- **`[ 🌐 Web Preview ]`**: Direct URL `http://localhost:3000/articles/{slug}` (or `/admin/articles` preview modal).
- **`[ ❌ Reject/Archive ]`**: `callback_data="archive:{article_id}"`

### 3.3 Message State Update (Post-Approval)

When the editor taps `[ ✅ Approve & Publish ]`, the message updates immediately in-place:

```
🎉 ARTICLE PUBLISHED LIVE!
━━━━━━━━━━━━━━━━━━━━━━━━━━
📝 Title: Next-Gen Autonomous AI Agents in Enterprise
📂 Category: Technology
👤 Approved by: @editor_handle
📅 Published: Oct 2, 2026, 21:15 UTC
🔒 Status: ✅ PUBLISHED

🔗 Live URL: http://localhost:3000/articles/next-gen-autonomous-ai-agents-in-enterprise
━━━━━━━━━━━━━━━━━━━━━━━━━━
```
*The inline buttons are replaced with a single button: `[ 🌐 View Live Article ]`.*

---

## 4. Bot Commands Specification

In addition to interactive notification cards, the editor can interact with the bot using slash commands:

| Command | Description | Example Output |
| :--- | :--- | :--- |
| `/start` | Setup check & prints user's Chat ID for `.env` | *"👋 Welcome Editor! Your Chat ID is `987654321`. Use this in `.env`."* |
| `/pending` | Lists recent unapproved `AI_DRAFT` articles | Displays cards with `[ ✅ Approve & Publish ]` buttons for each draft. |
| `/publish <id>` | Quickly publishes a specific article by ID | *"✅ Article #14 ('AI in Healthcare') published live!"* |
| `/stats` | Platform content status overview | *"📊 Stats: 12 Published, 3 AI Drafts Pending, 8 Categories."* |
| `/help` | Detailed guide of available bot capabilities | Displays command syntax and review instructions. |

---

## 5. Security & Authorization

To prevent unauthorized users on Telegram from publishing content to the blog:
1. **Chat ID Whitelist Check**:
   - The bot compares `update.message.chat.id` or `update.callback_query.from_user.id` against `TELEGRAM_CHAT_ID` or `TELEGRAM_ALLOWED_USERS` in `.env`.
2. **Rejection Handling**:
   - If an unauthorized user sends a command or clicks a button, the bot responds:
     *"⛔ Unauthorized: Your Telegram ID is not on the editorial whitelist."*
   - No backend mutations occur.

---

## 6. Configuration & Environment Variables

Add the following configuration to [BlogAI-Service/.env](file:///d:/project/Blog/BlogAI-Service/.env):

```ini
# Telegram Review Bot Settings
TELEGRAM_BOT_TOKEN="1234567890:ABCdefGHIjklMNOpqrsTUVwxyz"
TELEGRAM_CHAT_ID="987654321"
TELEGRAM_BOT_ENABLED=true
FRONTEND_URL="http://localhost:3000"
NOTIFY_ON_DRAFT=true
```

### Quick Setup Steps for the User:
1. Open Telegram and search for `@BotFather`.
2. Send `/newbot`, choose a name and username (e.g. `MyBlogReviewBot`).
3. Copy the HTTP API token into `TELEGRAM_BOT_TOKEN`.
4. Open the new bot and send `/start` — the bot will tell you your exact Chat ID to paste into `TELEGRAM_CHAT_ID`.

---

## 7. Step-by-Step Implementation Roadmap

### Phase 1: Core Client Extensions (`blog_client.py`)
- [ ] Add `publish_article(article_id)` to [BlogClient](file:///d:/project/Blog/BlogAI-Service/app/client/blog_client.py).
- [ ] Add `archive_article(article_id)` to [BlogClient](file:///d:/project/Blog/BlogAI-Service/app/client/blog_client.py).
- [ ] Add `get_pending_drafts(limit)` to query articles with `status="AI_DRAFT"`.
- [ ] Add `get_article(article_id)` for single article retrieval.

### Phase 2: Telegram Bot Service & Long-Polling Engine (`telegram_bot_service.py`)
- [ ] Create `app/services/telegram_bot_service.py` with an async polling engine (`getUpdates`).
- [ ] Implement `handle_callback_query` for `publish:{id}` and `archive:{id}` actions.
- [ ] Implement `handle_command` for `/start`, `/pending`, `/publish <id>`, and `/stats`.
- [ ] Integrate bot lifecycle into FastAPI lifespan in [app/main.py](file:///d:/project/Blog/BlogAI-Service/app/main.py) to run automatically when the AI service starts.

### Phase 3: Enhanced Review Card Notification (`notification_service.py`)
- [ ] Extend `notify_article_drafted(article)` to generate and attach the Telegram Inline Keyboard (`[ ✅ Approve & Publish ]`, `[ 🌐 Web Preview ]`, `[ ❌ Reject ]`).
- [ ] If `hero_image_url` is present, send via `sendPhoto` with formatted caption and buttons.
- [ ] Add fallback to rich text message if no image exists or photo payload fails.

### Phase 4: Triggers & Manual Dispatch Endpoints
- [ ] Trigger review card on draft synthesis in [jobs/generate_article.py](file:///d:/project/Blog/BlogAI-Service/jobs/generate_article.py) and [app/routers/agent.py](file:///d:/project/Blog/BlogAI-Service/app/routers/agent.py).
- [ ] Add endpoint `POST /api/telegram/review/{article_id}` in `BlogAI-Service` so editors can manually re-dispatch any draft from the Web UI to Telegram.

### Phase 5: Verification & End-to-End Testing
- [ ] Unit tests for `publish_article` and `archive_article` in `BlogClient`.
- [ ] Mock tests for Telegram callback queries and message editing.
- [ ] End-to-end test: synthesize draft -> receive card -> tap approve -> verify article status in [BlogApp/backend](file:///d:/project/Blog/BlogApp/backend) is `PUBLISHED`.
