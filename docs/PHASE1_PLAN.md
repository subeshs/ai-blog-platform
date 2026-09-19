# Implementation Plan: Core AI-Ready Blog Platform & Admin Authentication (Phase 1)

This document outlines the architecture, data models, and specifications of the Phase 1 core blogging platform for **BlogApp**—a production-grade, editorial-quality personal publication system designed for seamless integration with AI agents, research workflows, and automated pipelines.

---

## 1. System Architecture Overview

```
                          ┌────────────────────────────┐
                          │    Next.js 14+ Frontend    │
                          │   (TypeScript, Tailwind)   │
                          └─────────────┬──────────────┘
                                        │
                         REST API via Centralized Client
                               (fetch / JSON / JWT)
                                        │
                          ┌─────────────▼──────────────┐
                          │   FastAPI Python Backend   │
                          │(Pydantic v2, CORS, PyJWT)  │
                          └─────────────┬──────────────┘
                                        │
                              SQLAlchemy 2.0 ORM
                                        │
                          ┌─────────────▼──────────────┐
                          │    PostgreSQL / SQLite     │
                          │(Alembic Schema Migrations) │
                          └────────────────────────────┘
```

### Key Architectural Tenets:
1. **Decoupled Backend & Frontend**: Both applications are standalone and communicate exclusively via JSON REST APIs.
2. **Centralized Frontend API Client**: All HTTP requests are encapsulated in `frontend/src/lib/api.ts` with error handling, typing, Bearer token injection, and configurable base URL (`NEXT_PUBLIC_API_URL`).
3. **Database Portability**: SQLAlchemy 2.0 configured with `DATABASE_URL` supporting PostgreSQL (`postgresql://...`) with transparent fallback to local SQLite (`backend/blog.db`) for rapid local development and in-memory testing.
4. **Editorial Publication Design System**: Serif/Sans pairing, high-contrast typography, reading times, source citation cards, responsive layout, dark/light theme, and accessible semantic HTML.
5. **AI-Ready Schema**: Models include source citations, reading time, canonical URLs, SEO metadata, and draft/published/archived lifecycles tailored for future AI synthesis.
6. **JWT Authentication & Protection**: Password hashing via PBKDF2-HMAC-SHA256 (100,000 rounds) and HS256 signed JWT tokens guarding all `/api/admin/*` and `/admin/*` routes.

---

## 2. Project Structure

```
d:/project/BlogApp/
├── backend/
│   ├── app/
│   │   ├── models/
│   │   │   ├── user.py              # User model (admin, editor, author)
│   │   │   ├── article.py           # Article, ArticleTag, Source models
│   │   │   ├── category.py          # Category model
│   │   │   └── tag.py               # Tag model
│   │   ├── schemas/
│   │   │   ├── common.py            # Pagination params & response wrappers
│   │   │   ├── article.py           # ArticleCreate, ArticleUpdate, ArticleDetail, ArticleList
│   │   │   ├── category.py          # CategoryCreate, CategoryResponse
│   │   │   ├── tag.py               # TagCreate, TagResponse
│   │   │   └── auth.py              # LoginRequest, TokenResponse, UserResponse
│   │   ├── routers/
│   │   │   ├── articles.py          # Public article endpoints (paginated, latest, slug, category, archive)
│   │   │   ├── categories.py        # Public categories endpoints
│   │   │   ├── tags.py              # Public tags endpoints
│   │   │   ├── auth.py              # Login & current user profile endpoints
│   │   │   └── admin.py             # Guarded admin endpoints for articles, categories, tags, users
│   │   ├── services/
│   │   │   ├── auth_service.py      # PBKDF2 hashing & JWT creation/verification
│   │   │   └── article_service.py   # Slug generation, reading time calculation, excerpt generator
│   │   ├── database.py              # Normalized database engine, SessionLocal, Base
│   │   ├── config.py                # Pydantic Settings (.env.local support)
│   │   ├── main.py                  # FastAPI entrypoint, CORS, logging middleware
│   │   └── seed.py                  # Idempotent database seed script
│   ├── alembic/                     # Alembic database migrations
│   ├── tests/                       # Pytest test suite (15/15 passing)
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx           # Global layout (Theme detector script, Header, Footer)
│   │   │   ├── page.tsx             # Homepage: Hero/Featured dispatch, latest grid
│   │   │   ├── blog/                # /blog catalog & /blog/[slug] reader
│   │   │   ├── archive/             # Chronological archive grouped by Year & Month
│   │   │   ├── category/            # /category/[slug] filtered articles
│   │   │   ├── about/               # Publication manifesto & colophon
│   │   │   ├── login/               # Editorial login with auto-fill shortcut
│   │   │   ├── admin/               # Guarded control panel:
│   │   │   │   ├── page.tsx         # Dashboard metrics (Dispatches, Drafts, Staff Users)
│   │   │   │   ├── articles/        # Table view, search, status filters
│   │   │   │   ├── articles/new/    # Markdown composer with live preview & citation tools
│   │   │   │   ├── articles/[id]/edit
│   │   │   │   ├── categories/      # Category & Tag taxonomy manager
│   │   │   │   └── users/           # Staff directory & user management
│   │   │   ├── robots.ts            # Dynamic robots.txt
│   │   │   └── sitemap.ts           # Dynamic sitemap.xml
│   │   ├── components/              # Editorial UI components (MarkdownRenderer, Editor, Search, etc.)
│   │   ├── lib/                     # Typed API client (api.ts) with Bearer token management
│   │   └── types/                   # TypeScript interfaces
│   └── package.json
│
├── docs/                            # Project documentation & implementation plans
│   ├── PHASE1_PLAN.md
│   └── PHASE2_PLAN.md
│
├── docker-compose.yml
└── README.md
```

---

## 3. Database Schema Specification

- **`User`**:
  - `id`: Integer PK, autoincrement
  - `email`: String(255), unique, indexed
  - `password_hash`: String(255) — PBKDF2-HMAC-SHA256
  - `role`: String(50) — `admin`, `editor`, `author`
  - `created_at`: DateTime(timezone=True)
- **`Article`**:
  - `id`: Integer PK, autoincrement
  - `title`: String(255), indexed
  - `slug`: String(255), unique, indexed
  - `excerpt`: Text, nullable
  - `content_markdown`: Text (full markdown body)
  - `hero_image_url`: String(1024), nullable
  - `hero_image_alt`: String(255), nullable
  - `category_id`: Integer, ForeignKey(`categories.id`), indexed, nullable
  - `author_id`: Integer, ForeignKey(`users.id`), indexed, nullable
  - `status`: Enum (`DRAFT`, `PUBLISHED`, `ARCHIVED`), indexed, default `DRAFT`
  - `published_at`: DateTime(timezone=True), nullable, indexed
  - `created_at`: DateTime(timezone=True), default `now`
  - `updated_at`: DateTime(timezone=True), default `now`, onupdate `now`
  - `reading_time_minutes`: Integer, default 1
  - `seo_title`: String(255), nullable
  - `seo_description`: String(500), nullable
  - `canonical_url`: String(1024), nullable
- **`Category`**:
  - `id`: Integer PK
  - `name`: String(100), unique
  - `slug`: String(100), unique, indexed
  - `description`: Text, nullable
- **`Tag`**:
  - `id`: Integer PK
  - `name`: String(100), unique
  - `slug`: String(100), unique, indexed
- **`ArticleTag`**:
  - `article_id`: Integer, ForeignKey(`articles.id`, ondelete="CASCADE"), PK
  - `tag_id`: Integer, ForeignKey(`tags.id`, ondelete="CASCADE"), PK
- **`Source`**:
  - `id`: Integer PK
  - `article_id`: Integer, ForeignKey(`articles.id`, ondelete="CASCADE"), indexed
  - `title`: String(255)
  - `publisher`: String(255), nullable
  - `url`: String(1024)
  - `published_at`: DateTime(timezone=True), nullable

---

## 4. API Endpoints Specification

### Public Endpoints
- `GET /api/articles`: Paginated list of `PUBLISHED` articles. Supports `page`, `page_size`, `category_slug`, `tag_slug`, `search`.
- `GET /api/articles/{slug}`: Full details of a `PUBLISHED` article with sources, tags, author, and related articles.
- `GET /api/articles/latest`: Top N latest dispatches.
- `GET /api/articles/category/{slug}`: Category metadata + paginated dispatches.
- `GET /api/articles/archive`: Dispatches grouped by Year and Month.
- `GET /api/categories`: All categories with article counts.
- `GET /api/tags`: All tags with article counts.

### Auth Endpoints
- `POST /api/auth/login`: Authenticate with email and password, returning JWT access token and user profile.
- `GET /api/auth/me`: Validates JWT token and returns authenticated user identity.

### Guarded Admin Endpoints (`dependencies=[Depends(get_current_admin)]`)
- `GET /api/admin/stats`: Metrics dashboard (Total, Published, Drafts, Archived, Categories, Tags, Staff Users).
- `GET /api/admin/users`: List of all registered staff accounts.
- `GET /api/admin/articles`: Paginated list of all articles (including `DRAFT`, `ARCHIVED`), filterable by status.
- `GET /api/admin/articles/{id}`: Full article details by ID for editing.
- `POST /api/admin/articles`: Create article with title, markdown, tags, sources, SEO fields.
- `PUT /api/admin/articles/{id}`: Update article fields.
- `DELETE /api/admin/articles/{id}`: Delete article.
- `POST /api/admin/articles/{id}/publish`: Publish article and set timestamp.
- `POST /api/admin/articles/{id}/archive`: Archive article.
- Category & Tag CRUD endpoints.

---

## 5. Verification Results (Completed)

- **15/15 Pytest Tests Passed**:
  - Authentication rejection on unauthenticated calls (`401 Unauthorized`).
  - Successful login & JWT issuance.
  - Invalid password rejection.
  - User profile retrieval via `/api/auth/me`.
  - Article lifecycle transitions (`DRAFT` $\rightarrow$ `PUBLISHED` $\rightarrow$ `ARCHIVED`).
  - Category and tag CRUD operations.
  - User listing and metrics aggregation.
- **Next.js Production Build**: 16/16 routes compiled with zero errors.
