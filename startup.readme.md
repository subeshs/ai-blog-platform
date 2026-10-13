# 🚀 Local Platform Startup Guide

> 💡 **Prefer Docker?** To run the entire stack with PostgreSQL in 1 command via Docker Compose, see [development.readme.md](file:///d:/project/Blog/development.readme.md).

Run each service in a separate terminal from the repository root (`d:\project\Blog`).

---

### Terminal 1: Core Backend API (`:8000`)

```powershell
cd BlogApp\backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
* **API:** http://localhost:8000
* **Swagger Docs:** http://localhost:8000/docs
* **Health:** http://localhost:8000/health

---

### Terminal 2: AI Microservice & Scheduler (`:8001`)

```powershell
cd BlogAI-Service
..\BlogApp\backend\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```
* **AI API & Telegram Bot:** http://localhost:8001
* **Swagger Docs:** http://localhost:8001/docs
* **Health:** http://localhost:8001/health

---

### Terminal 3: Frontend UI (`:3000`)

```powershell
cd BlogApp\frontend
npm run dev
```
* **Public Blog:** http://localhost:3000
* **Admin Dashboard:** http://localhost:3000/admin
* **AI Studio:** http://localhost:3000/admin/ai

---

## 🔑 Default Editorial Credentials

| Role | Email | Password |
| :--- | :--- | :--- |
| **Super Admin** | `admin@journal.io` | `admin12345` |
| **Editor / M2M** | `editor@blogplatform.local` | `admin12345` |

---

## ⚡ Optional: Run Database Seed (First Time Only)

```powershell
cd BlogApp\backend
.\.venv\Scripts\Activate.ps1
python app\seed.py
```
