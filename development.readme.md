# 🐳 Development Mode Guide (Docker Compose)

Run the entire application stack locally using Docker Compose with **PostgreSQL 16**, hot-reloading, and dedicated schema isolation.

---

## ⚡ Quick Start (1 Command)

From the repository root (`d:\project\Blog`):

```bash
docker compose up -d --build
```

> **Hot Reloading Active**: Code changes in `BlogApp/backend`, `BlogAI-Service`, or `BlogApp/frontend` are mounted directly into containers. Saving any file will instantly reload without rebuilding!

---

## 🌐 Local Service URLs

| Service | Local URL | Description |
| :--- | :--- | :--- |
| **Frontend UI** | [http://localhost:3000](http://localhost:3000) | Next.js Blog & Editorial Dashboard |
| **Admin AI Studio** | [http://localhost:3000/admin/ai](http://localhost:3000/admin/ai) | Autonomous AI Research & Drafting |
| **Backend REST API** | [http://localhost:8000/docs](http://localhost:8000/docs) | FastAPI Swagger UI |
| **AI Microservice** | [http://localhost:8001/docs](http://localhost:8001/docs) | AI Pipeline & Scheduler Swagger UI |
| **PostgreSQL 16** | `localhost:5432` | Accessible via TablePlus, DBeaver, or psql |

---

## 🔑 Default Login Credentials

| Role | Email | Password |
| :--- | :--- | :--- |
| **Super Admin** | `admin@journal.io` | `admin12345` |
| **Editor / M2M** | `editor@blogplatform.local` | `admin12345` |

---

## 📋 Daily Docker Commands

### 1. Check Container Health & Status
```bash
docker compose ps
```
*Expected: 4 containers (`blog_postgres_dev`, `blog_backend_dev`, `blog_ai_service_dev`, `blog_frontend_dev`) in state `Up (healthy)`.*

### 2. View Live Streaming Logs
```bash
# View combined logs across all services
docker compose logs -f

# View logs for a specific service
docker compose logs -f backend
docker compose logs -f ai-service
docker compose logs -f frontend
docker compose logs -f db
```

### 3. Restart a Specific Service
```bash
docker compose restart backend
docker compose restart ai-service
docker compose restart frontend
```

### 4. Stop Services
```bash
# Pause containers (keeps data intact)
docker compose stop

# Stop and remove containers (preserves database volumes)
docker compose down
```

---

## 🗄️ Database Management (PostgreSQL 16)

### Connection Details for GUI Tools (DBeaver / TablePlus / VS Code)
- **Host**: `localhost`
- **Port**: `5432`
- **Database**: `blogdb`
- **User**: `bloguser`
- **Password**: `blogsecret123`
- **Schemas**:
  - `public`: Core articles, categories, users, tags
  - `ai`: Cached topics, scheduler configs, job logs

### Open PostgreSQL Interactive CLI (psql)
```bash
docker exec -it blog_postgres_dev psql -U bloguser -d blogdb
```

Useful psql commands:
```sql
\dn              -- List schemas (public, ai)
\dt public.*     -- List backend tables
\dt ai.*         -- List AI service tables
SELECT * FROM public.articles LIMIT 5;
\q               -- Exit psql
```

---

## 🧪 Seeding & Database Operations

### Seed Database with Sample Articles & Categories
```bash
docker exec -it blog_backend_dev python app/seed.py
```

### Run Alembic Migrations Manually
*(Migrations run automatically on boot, but can also be run manually)*:
```bash
docker exec -it blog_backend_dev alembic upgrade head
```

---

## 🧹 Resetting & Fresh Start

To wipe all data, reset database tables, and rebuild from scratch:

```bash
# 1. Stop containers and destroy volumes
docker compose down -v

# 2. Rebuild and launch fresh
docker compose up -d --build
```

---

## 🛠️ Troubleshooting

| Issue | Solution |
| :--- | :--- |
| **Port already allocated (`8000`, `3000`, etc.)** | Ensure native dev servers in other terminals are stopped (`Ctrl + C`). Check with: `netstat -ano \| findstr ":8000 :3000"` |
| **Dependencies changed in `requirements.txt` / `package.json`** | Rebuild the images: `docker compose up -d --build` |
| **Docker Desktop not running** | Start Docker Desktop on Windows before running commands. |
