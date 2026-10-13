# Production Deployment Guide: AI Blog Platform

This comprehensive guide covers deploying the **AI Blog Platform** to any standard Linux VPS (Ubuntu 22.04/24.04, Debian 12, AWS EC2, DigitalOcean Droplet, Hetzner, Linode, etc.) using Docker and Docker Compose.

---

## 1. System Architecture

The application is deployed as a coordinated set of 5 containerized services running on an internal Docker bridge network (`blog_net`), exposed to the internet strictly via a high-performance Nginx Reverse Proxy gateway:

```
                      Internet / Browser / Telegram
                                    │
                                    ▼
                    ┌──────────────────────────────┐
                    │     Port 80 / 443 (Nginx)    │
                    │         blog_gateway         │
                    └───────────────┬──────────────┘
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        │                           │                           │
        ▼                           ▼                           ▼
┌───────────────┐           ┌───────────────┐           ┌───────────────┐
│ Next.js App   │           │ FastAPI Core  │           │ AI Service    │
│ blog_frontend │           │ blog_backend  │           │ blog_ai_serv. │
│ (Port 3000)   │           │ (Port 8000)   │           │ (Port 8001)   │
└───────────────┘           └───────┬───────┘           └───────┬───────┘
                                    │                           │
                                    │   PostgreSQL 16 (blogdb)   │
                                    ├─── public: users,articles │
                                    └─── ai: topics,scheduler ──┘
```

### Microservice Routing Table
| External Route | Target Microservice | Protocol | Special Config |
| :--- | :--- | :--- | :--- |
| `/` and `/_next/*` | `blog_frontend:3000` | HTTP/1.1 | Static asset caching (365d) |
| `/api/*` | `blog_backend:8000/api/*` | HTTP/1.1 | Standard REST API |
| `/ai/*` | `blog_ai_service:8001/api/*` | HTTP/1.1 | `proxy_buffering off` (SSE streams) |
| `/ws/*` | `blog_ai_service:8001/ws/*` | WebSocket | Connection & Upgrade headers |
| `/uploads/*` | `blog_ai_service:8001/uploads/*` | HTTP/1.1 | Static image caching (7d) |
| `/health` | `blog_gateway` | HTTP/1.1 | Gateway probe returning `200` |

---

## 2. Server Prerequisites

### Recommended Minimum Specifications
- **CPU**: 2 vCPUs
- **RAM**: 2 GB (4 GB recommended if building frontend on the host)
- **Disk**: 25 GB SSD
- **OS**: Ubuntu 22.04 LTS / 24.04 LTS or Debian 12
- **DNS**: A record pointing `yourdomain.com` (and optionally `www.yourdomain.com`) to your server's public IPv4.

---

## 3. Step-by-Step Installation

### Step 1: Install Docker & Docker Compose on Ubuntu/Debian

SSH into your server:
```bash
ssh user@your_server_ip
```

Update system packages and install Docker:
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y ca-certificates curl gnupg lsb-release

# Install Docker Engine & Compose plugin
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Enable Docker service and grant user permission
sudo systemctl enable docker
sudo systemctl start docker
sudo usermod -aG docker $USER
```
*(Log out and log back in for docker group permissions to take effect)*

Verify installation:
```bash
docker --version
docker compose version
```

---

### Step 2: Clone Repository

```bash
git clone https://github.com/your-username/your-repo.git /opt/blog-platform
cd /opt/blog-platform
```

---

### Step 3: Configure Environment Variables

Create your production environment file from the provided template:
```bash
cp .env.production.example .env.production
nano .env.production
```

#### Generating Secure Keys
Generate two secure 256-bit hexadecimal keys for `SECRET_KEY` and `JWT_SECRET_KEY`:
```bash
openssl rand -hex 32
```

#### Required Variables to Set in `.env.production`:
```env
DOMAIN=yourdomain.com
HTTP_PORT=80
HTTPS_PORT=443

# PostgreSQL
POSTGRES_USER=bloguser
POSTGRES_PASSWORD=YOUR_STRONG_PASSWORD_HERE
POSTGRES_DB=blogdb

# Security Keys
SECRET_KEY=paste_generated_hex_key_here
JWT_SECRET_KEY=paste_generated_hex_key_here
CORS_ORIGINS=https://yourdomain.com,http://localhost

# AI & Telegram
AI_API_KEY=your_gemini_or_openai_api_key
TELEGRAM_BOT_TOKEN=your_botfather_token
TELEGRAM_CHAT_ID=your_chat_id
TELEGRAM_BOT_ENABLED=true
```

---

### Step 4: Build and Launch Containers

Build all production images and launch in detached mode:
```bash
docker compose --env-file .env.production -f docker-compose.prod.yml up -d --build
```

Monitor container startup:
```bash
docker compose --env-file .env.production -f docker-compose.prod.yml ps
```

All 5 services should show state `Up` (with `healthy` status on backend, db, and ai-service).

---

### Step 5: Database Migrations / Admin Creation

Once the containers are up, the backend automatically initializes tables via SQLAlchemy on startup.

To create your initial superadmin user or verify database tables:
```bash
# Enter the backend container
docker exec -it blog_backend python -c "
from app.database import SessionLocal, init_db
from app.models.user import User
from app.core.security import get_password_hash

db = SessionLocal()
admin = db.query(User).filter(User.email == 'admin@yourdomain.com').first()
if not admin:
    admin = User(
        email='admin@yourdomain.com',
        password_hash=get_password_hash('ChangeMe123!'),
        role='admin'
    )
    db.add(admin)
    db.commit()
    print('Superadmin created: admin@yourdomain.com')
else:
    print('Admin user already exists.')
"
```

---

## 4. Setting up Free SSL with Let's Encrypt (Certbot)

To secure your deployment with HTTPS using Certbot:

### Method A: Host-Level Certbot (Recommended & Simplest)

1. Temporarily install Certbot on the host:
   ```bash
   sudo apt install -y certbot
   ```

2. Temporarily stop the gateway:
   ```bash
   docker compose -f docker-compose.prod.yml stop gateway
   ```

3. Obtain standalone certificate:
   ```bash
   sudo certbot certonly --standalone -d yourdomain.com -d www.yourdomain.com
   ```

4. Mount the certificates into Nginx:
   In `docker-compose.prod.yml`, add volume mounts to `gateway`:
   ```yaml
   gateway:
     volumes:
       - /etc/letsencrypt:/etc/letsencrypt:ro
   ```

5. Enable HTTPS in `docker/nginx/nginx.conf`:
   ```nginx
   server {
       listen 80;
       server_name yourdomain.com www.yourdomain.com;
       return 301 https://$host$request_uri;
   }

   server {
       listen 443 ssl http2;
       server_name yourdomain.com www.yourdomain.com;

       ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
       ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
       ssl_protocols TLSv1.2 TLSv1.3;
       ssl_ciphers HIGH:!aNULL:!MD5;

       # ... (rest of locations as defined in nginx.conf)
   }
   ```

6. Restart the gateway:
   ```bash
   docker compose --env-file .env.production -f docker-compose.prod.yml up -d gateway
   ```

7. Automated Renewal Hook:
   Add a renewal hook in `/etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh`:
   ```bash
   #!/bin/bash
   docker compose -f /opt/blog-platform/docker-compose.prod.yml restart gateway
   ```
   ```bash
   sudo chmod +x /etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh
   ```

---

## 5. Operations & Maintenance

### Viewing Service Logs
```bash
# View combined live logs
docker compose -f docker-compose.prod.yml logs -f

# View logs for a specific service
docker compose -f docker-compose.prod.yml logs -f ai-service
docker compose -f docker-compose.prod.yml logs -f backend
docker compose -f docker-compose.prod.yml logs -f frontend
docker compose -f docker-compose.prod.yml logs -f gateway
```

### Zero-Downtime Application Updates
When pulling new code changes:
```bash
git pull origin main

# Rebuild and replace updated containers
docker compose --env-file .env.production -f docker-compose.prod.yml up -d --build
```

### PostgreSQL Backups
To create an automated database backup:
```bash
# Create backup directory
mkdir -p /opt/backups

# Export dump
docker exec -t blog_postgres pg_dump -U bloguser blogdb | gzip > /opt/backups/blogdb_$(date +%Y%m%d_%H%M%S).sql.gz
```

To restore from a backup:
```bash
gunzip -c /opt/backups/blogdb_YYYYMMDD_HHMMSS.sql.gz | docker exec -i blog_postgres psql -U bloguser -d blogdb
```

### Inspecting Persistent Volumes
All persistent data is stored in Docker volumes:
- `postgres_data`: All database data (both `public` backend tables and `ai` service tables).
- `media_uploads`: Generated cover photos and uploaded assets.
- `ai_logs`: Production AI pipeline audit logs.

```bash
docker volume ls | grep blog_
```

---

## 6. Health Checks & Verification

After deployment, test your public endpoints:

1. **Gateway Health Probe**:
   ```bash
   curl -i http://localhost/health
   # Expected: HTTP/1.1 200 OK -> gateway-healthy
   ```

2. **Backend Health Probe**:
   ```bash
   curl -i http://localhost/api/health
   # Expected: HTTP/1.1 200 OK -> {"status":"healthy"}
   ```

3. **AI Service Health Probe**:
   ```bash
   curl -i http://localhost/ai/health
   # Expected: HTTP/1.1 200 OK -> {"status":"healthy"}
   ```

4. **Frontend SSR**:
   ```bash
   curl -i http://localhost/
   # Expected: HTTP/1.1 200 OK with rendered HTML
   ```
