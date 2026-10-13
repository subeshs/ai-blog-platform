from app.models.article import Article, ArticleStatus
from app.models.category import Category
from app.models.tag import Tag


def test_unauthenticated_admin_access_rejected(client):
    """Admin endpoints should reject unauthenticated requests with 401."""
    res = client.get("/api/admin/stats")
    assert res.status_code == 401
    assert "token required" in res.json()["detail"].lower()


def test_auth_login_success(client, db_session):
    """Test successful login with email and password."""
    res = client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "admin12345"},
    )
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "test@example.com"
    assert data["user"]["role"] == "admin"


def test_auth_login_invalid(client, db_session):
    """Test login failure with wrong credentials."""
    res = client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "wrongpassword"},
    )
    assert res.status_code == 401
    assert "incorrect email or password" in res.json()["detail"].lower()


def test_auth_me(admin_client):
    """Test /api/auth/me returns current user info."""
    res = admin_client.get("/api/auth/me")
    assert res.status_code == 200
    data = res.json()
    assert data["email"] == "test@example.com"
    assert data["role"] == "admin"


def test_admin_create_and_publish_article(admin_client, client, db_session):
    cat = db_session.query(Category).first()
    tag = db_session.query(Tag).first()

    payload = {
        "title": "Autonomous Coding Agents in 2026",
        "content_markdown": """# Autonomous Coding Agents

Autonomous agents are transforming how modern software systems are engineered.
They reason across entire repositories, test hypotheses, and verify solutions.

```python
def deploy_agent():
    return True
```
""",
        "category_id": cat.id,
        "tag_ids": [tag.id],
        "status": "DRAFT",
        "sources": [
            {
                "title": "Agentic Benchmarks",
                "publisher": "AI Institute",
                "url": "https://example.com/agents",
            }
        ],
    }

    # Create article as DRAFT
    res = admin_client.post("/api/admin/articles", json=payload)
    assert res.status_code == 201
    data = res.json()
    assert data["title"] == "Autonomous Coding Agents in 2026"
    assert data["slug"] == "autonomous-coding-agents-in-2026"
    assert data["status"] == "DRAFT"
    assert data["reading_time_minutes"] >= 1
    assert len(data["sources"]) == 1
    article_id = data["id"]

    # Public endpoint should not show draft
    pub_res = client.get("/api/articles")
    assert pub_res.json()["total"] == 0

    # Publish article via admin endpoint
    pub_action = admin_client.post(f"/api/admin/articles/{article_id}/publish")
    assert pub_action.status_code == 200
    assert pub_action.json()["status"] == "PUBLISHED"
    assert pub_action.json()["published_at"] is not None

    # Public endpoint should now list it
    pub_res2 = client.get("/api/articles")
    assert pub_res2.json()["total"] == 1
    assert pub_res2.json()["items"][0]["id"] == article_id


def test_admin_update_and_archive_article(admin_client, client, db_session):
    cat = db_session.query(Category).first()

    # Create initial article
    res = admin_client.post(
        "/api/admin/articles",
        json={
            "title": "Initial Title",
            "content_markdown": "Initial content",
            "category_id": cat.id,
            "status": "PUBLISHED",
        },
    )
    art_id = res.json()["id"]

    # Update title
    update_res = admin_client.put(
        f"/api/admin/articles/{art_id}",
        json={"title": "Updated Title"},
    )
    assert update_res.status_code == 200
    assert update_res.json()["title"] == "Updated Title"

    # Archive article
    arch_res = admin_client.post(f"/api/admin/articles/{art_id}/archive")
    assert arch_res.status_code == 200
    assert arch_res.json()["status"] == "ARCHIVED"

    # Check public listing does not show archived
    pub_res = client.get("/api/articles")
    assert pub_res.json()["total"] == 0


def test_admin_delete_article(admin_client, db_session):
    res = admin_client.post(
        "/api/admin/articles",
        json={
            "title": "To Be Deleted",
            "content_markdown": "Temporary content",
        },
    )
    art_id = res.json()["id"]

    del_res = admin_client.delete(f"/api/admin/articles/{art_id}")
    assert del_res.status_code == 204

    # Verify not found in admin
    get_res = admin_client.get(f"/api/admin/articles/{art_id}")
    assert get_res.status_code == 404


def test_admin_category_and_tag_crud(admin_client, db_session):
    # Category Create
    cat_res = admin_client.post(
        "/api/admin/categories",
        json={"name": "Quantum Computing", "description": "Qubits and algorithms"},
    )
    assert cat_res.status_code == 201
    cat_data = cat_res.json()
    assert cat_data["name"] == "Quantum Computing"
    assert cat_data["slug"] == "quantum-computing"
    cat_id = cat_data["id"]

    # Category Update
    cat_up = admin_client.put(
        f"/api/admin/categories/{cat_id}",
        json={"name": "Applied Quantum Computing"},
    )
    assert cat_up.status_code == 200
    assert cat_up.json()["name"] == "Applied Quantum Computing"

    # Tag Create
    tag_res = admin_client.post("/api/admin/tags", json={"name": "Qubits"})
    assert tag_res.status_code == 201
    assert tag_res.json()["slug"] == "qubits"
    tag_id = tag_res.json()["id"]

    # Tag Delete
    del_tag = admin_client.delete(f"/api/admin/tags/{tag_id}")
    assert del_tag.status_code == 204

    # Category Delete
    del_cat = admin_client.delete(f"/api/admin/categories/{cat_id}")
    assert del_cat.status_code == 204


def test_admin_stats(admin_client, db_session):
    # Create 1 draft and 1 published
    admin_client.post(
        "/api/admin/articles",
        json={"title": "Draft 1", "content_markdown": "Content", "status": "DRAFT"},
    )
    admin_client.post(
        "/api/admin/articles",
        json={"title": "Pub 1", "content_markdown": "Content", "status": "PUBLISHED"},
    )

    res = admin_client.get("/api/admin/stats")
    assert res.status_code == 200
    data = res.json()
    assert data["total_articles"] == 2
    assert data["draft_articles"] == 1
    assert data["published_articles"] == 1
    assert data["total_users"] >= 1


def test_admin_get_users(admin_client, db_session):
    # Authenticated should return user list
    res = admin_client.get("/api/admin/users")
    assert res.status_code == 200
    users = res.json()
    assert len(users) >= 1
    assert users[0]["email"] == "test@example.com"
    assert users[0]["role"] == "admin"
    assert "password_hash" not in users[0]  # Ensure password hash is sanitized


def test_admin_create_article_with_tag_names_and_image_prompt(admin_client, db_session):
    """Test auto-creation of tags from string names and persisting hero_image_prompt."""
    payload = {
        "title": "Quantum Advantage Explained",
        "content_markdown": "# Quantum Advantage\n\nFull analysis of quantum supremacy.",
        "status": "AI_DRAFT",
        "tag_names": ["Quantum", "Physics", "Computing"],
        "hero_image_prompt": "Cinematic 3D render of superconducting qubits glowing in neon blue",
    }

    res = admin_client.post("/api/admin/articles", json=payload)
    assert res.status_code == 201
    data = res.json()
    assert data["title"] == "Quantum Advantage Explained"
    assert data["status"] == "AI_DRAFT"
    assert data["hero_image_prompt"] == "Cinematic 3D render of superconducting qubits glowing in neon blue"
    assert len(data["tags"]) == 3
    tag_names = [t["name"] for t in data["tags"]]
    assert "Quantum" in tag_names
    assert "Physics" in tag_names
    assert "Computing" in tag_names


def test_admin_m2m_service_token_access(client, db_session):
    """Test that an M2M Service JWT with role='service' can access admin stats and articles."""
    import jwt
    from datetime import datetime, timezone, timedelta
    from app.config import settings

    m2m_token = jwt.encode(
        {
            "sub": "service:blog-ai",
            "iss": "blog-ai-service",
            "aud": "blog-core-backend",
            "role": "service",
            "scopes": ["articles:read", "articles:write", "categories:read"],
            "exp": datetime.now(timezone.utc) + timedelta(minutes=15),
            "iat": datetime.now(timezone.utc),
        },
        settings.SECRET_KEY,
        algorithm="HS256",
    )

    headers = {"Authorization": f"Bearer {m2m_token}"}
    res = client.get("/api/admin/stats", headers=headers)
    assert res.status_code == 200
    assert "total_articles" in res.json()

    # Test creating article with M2M service token
    payload = {
        "title": "M2M Generated Article",
        "content_markdown": "Autonomous content synthesized by BlogAI-Service",
        "status": "AI_DRAFT",
    }
    create_res = client.post("/api/admin/articles", json=payload, headers=headers)
    assert create_res.status_code == 201
    assert create_res.json()["title"] == "M2M Generated Article"
    assert create_res.json()["status"] == "AI_DRAFT"

    # Test least privilege: M2M service token cannot access user accounts
    users_res = client.get("/api/admin/users", headers=headers)
    assert users_res.status_code == 403
    assert "lacks required scope 'users:read'" in users_res.json()["detail"]


