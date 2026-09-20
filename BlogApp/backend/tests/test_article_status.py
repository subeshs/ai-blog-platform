import pytest
from app.models.article import Article, ArticleStatus

def test_create_and_query_ai_draft_article(admin_client, client, db_session):
    # 1. Create an AI_DRAFT article via admin endpoint
    create_payload = {
        "title": "Quantum Error Mitigation Breakthrough",
        "content_markdown": "## Quantum Breakthrough\n\nRecent advances demonstrate effective error suppression...",
        "excerpt": "A deep dive into quantum error mitigation.",
        "status": "AI_DRAFT",
        "sources": [
            {
                "title": "arXiv:2501.99999",
                "publisher": "arXiv",
                "url": "https://arxiv.org/abs/2501.99999"
            }
        ]
    }
    response = admin_client.post("/api/admin/articles", json=create_payload)
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["status"] == "AI_DRAFT"
    assert data["title"] == create_payload["title"]
    article_id = data["id"]

    # 2. Verify AI_DRAFT does not appear in public /api/articles
    public_res = client.get("/api/articles")
    assert public_res.status_code == 200
    public_items = public_res.json()["items"]
    assert all(item["id"] != article_id for item in public_items)

    # 3. Verify it appears in /api/admin/articles when filtering for AI_DRAFT
    admin_filter_res = admin_client.get("/api/admin/articles?status=AI_DRAFT")
    assert admin_filter_res.status_code == 200
    filtered_items = admin_filter_res.json()["items"]
    assert any(item["id"] == article_id for item in filtered_items)

    # 4. Verify admin stats counts ai_draft_articles
    stats_res = admin_client.get("/api/admin/stats")
    assert stats_res.status_code == 200
    stats_data = stats_res.json()
    assert stats_data.get("ai_draft_articles", 0) >= 1

    # 5. Transition AI_DRAFT to PUBLISHED via publish endpoint
    publish_res = admin_client.post(f"/api/admin/articles/{article_id}/publish")
    assert publish_res.status_code == 200
    assert publish_res.json()["status"] == "PUBLISHED"

    # 6. Now verify it appears in public /api/articles
    public_res_after = client.get("/api/articles")
    assert public_res_after.status_code == 200
    assert any(item["id"] == article_id for item in public_res_after.json()["items"])
