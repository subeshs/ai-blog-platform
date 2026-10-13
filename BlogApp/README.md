# The Synthesis — AI-Ready Editorial Blog Platform

A production-grade, high-aesthetic blogging and editorial platform engineered with **Next.js 14 (App Router, TypeScript, Tailwind CSS)** and **Python FastAPI (SQLAlchemy 2.0, SQLite/PostgreSQL, Pydantic v2, Alembic, PyJWT)**.

Features clean editorial typography, full Markdown authoring with live split-preview, dynamic SEO metadata, primary source citations, JWT authentication guarding, and a comprehensive editorial control panel.

---

## Architecture Overview

```
BlogApp/
├── backend/                  # FastAPI REST API & SQLAlchemy ORM
│   ├── app/
│   │   ├── models/           # User, Article, Category, Tag, Source models
│   │   ├── schemas/          # Pydantic v2 request/response schemas
│   │   ├── routers/          # Public, Auth & Admin REST endpoints
│   │   ├── services/         # Auth (PBKDF2/JWT), slug generation, reading time
│   │   ├── config.py         # Pydantic BaseSettings (.env.local support)
│   │   ├── database.py       # Engine, SessionLocal, Base (normalized SQLite path)
│   │   ├── main.py           # FastAPI entrypoint, CORS, request logging
│   │   └── seed.py           # Idempotent editorial database seed script
│   ├── alembic/              # Database migration scripts
│   ├── tests/                # Pytest test suite (15/15 passing)
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/                 # Next.js 14 App Router & Tailwind CSS
│   ├── src/
│   │   ├── app/              # Public, Auth & Guarded Admin routes
│   │   │   ├── page.tsx      # Homepage (Hero dispatch, latest grid, topic pills)
│   │   │   ├── blog/         # Dispatches catalog & /blog/[slug] reader
│   │   │   ├── archive/      # Chronological archive grouped by Year & Month
│   │   │   ├── category/     # /category/[slug] filtered articles
│   │   │   ├── about/        # Editorial colophon & manifesto
│   │   │   ├── login/        # Editorial sign-in with auto-fill shortcut
│   │   │   ├── admin/        # Guarded control panel:
│   │   │   │   ├── page.tsx          # Metrics overview (Dispatches, Drafts, Users)
│   │   │   │   ├── articles/         # Table view, search, status filters
│   │   │   │   ├── articles/new/     # Full Markdown composer with live preview
│   │   │   │   ├── articles/[id]/edit# Article editor
│   │   │   │   ├── categories/       # Category & Tag manager
│   │   │   │   └── users/            # Staff directory & user management
│   │   │   ├── robots.ts     # Dynamic robots.txt
│   │   │   └── sitemap.ts    # Dynamic sitemap.xml
│   │   ├── components/       # Editorial UI (MarkdownRenderer, Editor, Search, Navbar)
│   │   ├── lib/              # Centralized API client (api.ts) with Bearer tokens
│   │   └── types/            # TypeScript interfaces
│   ├── Dockerfile
│   └── package.json
│
├── docker-compose.yml        # Multi-container orchestration (DB, Backend, Frontend)
└── README.md
```

---

## 1. Quick Local Setup (Windows / PowerShell)

### Prerequisites
- **Python 3.11+** installed (`python --version`)
- **Node.js 18+** & npm installed (`node --version`)

---

### Step 1: Backend Setup & Launch

Open a PowerShell terminal in the repository root:

```powershell
# Navigate to backend from the repository root
cd BlogApp\backend
# (or full path: cd d:\project\Blog\BlogApp\backend)

# Activate virtual environment (already created)
.\.venv\Scripts\Activate.ps1

# (Optional) Install dependencies if needed
pip install -r requirements.txt

# Seed database with initial users, categories, tags, and articles
python app\seed.py

# Start the FastAPI backend server
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- **Backend API:** [http://127.0.0.1:8000](http://127.0.0.1:8000)
- **Interactive Swagger Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Health Endpoint:** [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

---

### Step 2: Frontend Setup & Launch

Open a **second** PowerShell terminal:

```powershell
# Navigate to frontend from the repository root
cd BlogApp\frontend
# (or full path: cd d:\project\Blog\BlogApp\frontend)

# (Optional) Install dependencies if needed
npm install

# Start the Next.js development server
npm run dev
```

- **Live Application:** [http://localhost:3000](http://localhost:3000)
- **Admin Suite:** [http://localhost:3000/admin](http://localhost:3000/admin)
- **Editorial Login:** [http://localhost:3000/login](http://localhost:3000/login)

---

## 2. Default Editorial Credentials

| Email | Password | Role | Description |
| :--- | :--- | :--- | :--- |
| `admin@journal.io` | `admin12345` | `admin` | Primary administrative account |
| `alexander.vance@journal.io` | `admin12345` | `admin` | Editorial persona & author of pre-seeded essays |

> On the `/login` page, click the **"Auto-fill"** shortcut to fill the default credentials instantly.

---

## 3. How to Use the Application

### A. Public Reader Experience

1. **Homepage (`/`)**:
   - **Hero Dispatch**: Highlights the primary featured article with reading time, category tag, and publication date.
   - **Secondary Highlights & Latest Dispatches**: Grid showing published essays.
   - **Topic Taxonomy**: Click any category pill (e.g., *Artificial Intelligence*, *Systems Architecture*) to filter.
2. **Dispatches Catalog (`/blog`)**:
   - Browse all published articles with category tabs.
   - **Live Search**: Use the search bar to filter by title or keywords without full-page reloads.
3. **Article Reader (`/blog/[slug]`)**:
   - Full Markdown rendering with syntax highlighting for code blocks, blockquotes, and tables.
   - **Primary Sources Section**: Citations to original research papers and technical documentation with outbound links.
   - **Related Dispatches**: Suggested reading from the same category.
4. **Chronological Archive (`/archive`)**:
   - Articles grouped chronologically by Year and Month.
5. **Theme Switcher**:
   - Toggle between **Dark** and **Light** mode using the sun/moon button in the top navigation bar.

---

### B. Editorial Control Panel (`/admin`)

The admin suite is **guarded with JWT authentication**. Visiting `/admin` while logged out automatically redirects to `/login?redirect=/admin`.

1. **Dashboard (`/admin`)**:
   - Overview metrics: **Total Dispatches**, **Published**, **Drafts**, **Archived**, **Categories**, **Tags**, and **Staff Users**.
   - **Quick Actions**: "Draft New Dispatch" and "Manage Users".
   - Recent dispatches table with quick "Edit" buttons.
2. **Drafting a New Dispatch (`/admin/articles/new`)**:
   - **Title & Slug**: Title auto-generates a clean URL slug (or customize it manually).
   - **Markdown Editor**: Full editor with formatting toolbar (Headings, Bold, Italic, Code, Blockquote, Link).
   - **Live Split-Preview Mode**: Click the preview toggle to see how your Markdown will render side-by-side.
   - **Category & Tags**: Multi-select tags and assign to a category.
   - **Primary Sources / Citations**: Add external reference URLs, publishers, and publication dates.
   - **Status Selection**: Save as `DRAFT` for review or `PUBLISHED` for immediate live release.
3. **Articles Management (`/admin/articles`)**:
   - Filter articles by status: `ALL`, `PUBLISHED`, `DRAFT`, `ARCHIVED`.
   - Actions per article:
     - **Publish**: Instantly make a draft live.
     - **Archive**: Remove from public feed without deleting data.
     - **Edit**: Modify title, markdown body, images, or citations.
     - **Delete**: Permanently remove.
4. **Categories & Tags (`/admin/categories`)**:
   - Create, edit, and delete categories and tags.
   - View how many articles are attached to each taxonomy item.
5. **Users & Staff (`/admin/users`)**:
   - View all registered editorial accounts, emails, roles (`admin`), account status (`Active`), and registration dates.
6. **Signing Out**:
   - **Top Navigation Bar**: Click **"Logout"** next to your email in the top bar from any page on the site.
   - **Sidebar**: Click **"Logout"** inside the Active Editor card or at the bottom of the admin menu.

---

## 4. Running Automated Tests

The test suite runs against an isolated in-memory SQLite database and executes in **~2.5 seconds**:

```powershell
# Navigate to backend from the repository root
cd BlogApp\backend
# (or full path: cd d:\project\Blog\BlogApp\backend)

.\.venv\Scripts\python -m pytest tests -v
```

### Test Results (15/15 Passing):
- `test_unauthenticated_admin_access_rejected`: Asserts `/api/admin/*` returns `401 Unauthorized` without token.
- `test_auth_login_success`: Validates password verification and JWT issuance.
- `test_auth_login_invalid`: Validates wrong password rejection.
- `test_auth_me`: Validates `/api/auth/me` user profile endpoint.
- `test_admin_create_and_publish_article`: Validates article lifecycle (`DRAFT` $\rightarrow$ `PUBLISHED`).
- `test_admin_update_and_archive_article`: Validates field updates and `ARCHIVED` status.
- `test_admin_delete_article`: Validates article deletion.
- `test_admin_category_and_tag_crud`: Validates category and tag CRUD.
- `test_admin_stats`: Validates metrics aggregation (including `total_users`).
- `test_admin_get_users`: Validates sanitized user list retrieval.
- `test_public_articles_only_shows_published`: Ensures drafts/archived are never exposed publicly.
- `test_get_article_by_slug`: Validates slug resolution and 404 handling.
- `test_get_latest_articles`: Validates limit parameter and chronological ordering.
- `test_get_articles_by_category`: Validates category slug filtering.
- `test_get_articles_archive`: Validates year/month grouping.

---

## 5. Production Docker Compose (Optional)

When you are ready to deploy to a server or test with PostgreSQL 16:

```bash
docker compose up --build
```

- Spins up **PostgreSQL 16** container, **FastAPI** container, and **Next.js** container.
- Persistent data is stored in the `postgres_data` Docker volume.

---

## 6. Environment Reference

### Backend (`backend/.env` or `backend/.env.local`)
```env
# SQLite Local (Default)
DATABASE_URL=sqlite:///./blog.db

# PostgreSQL (For Docker / Production)
# DATABASE_URL=postgresql://bloguser:blogsecret123@localhost:5432/blogdb

SECRET_KEY=development-secret-key-change-in-production-123456
ENVIRONMENT=development
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

### Frontend (`frontend/.env.local`)
```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```
