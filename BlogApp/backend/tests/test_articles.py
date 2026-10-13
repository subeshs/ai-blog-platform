from datetime import datetime, timezone, timedelta
from app.models.article import Article, ArticleStatus, Source
from app.models.category import Category
from app.models.tag import Tag
from app.models.user import User


def test_public_articles_only_shows_published(client, db_session):
    cat = db_session.query(Category).first()
    author = db_session.query(User).first()

    # Create one published article
    pub_art = Article(
        title="Published Post",
        slug="published-post",
        excerpt="An excerpt for published post",
        content_markdown="# Published Content\n\nThis is a published article.",
        status=ArticleStatus.PUBLISHED,
        published_at=datetime.now(timezone.utc),
        category_id=cat.id,
        author_id=author.id,
        reading_time_minutes=1,
    )
    # Create one draft article
    draft_art = Article(
        title="Draft Post",
        slug="draft-post",
        content_markdown="# Draft Content",
        status=ArticleStatus.DRAFT,
        category_id=cat.id,
        author_id=author.id,
        reading_time_minutes=1,
    )
    # Create one archived article
    arch_art = Article(
        title="Archived Post",
        slug="archived-post",
        content_markdown="# Archived Content",
        status=ArticleStatus.ARCHIVED,
        category_id=cat.id,
        author_id=author.id,
        reading_time_minutes=1,
    )
    db_session.add_all([pub_art, draft_art, arch_art])
    db_session.commit()

    # Request public articles list
    res = client.get("/api/articles")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["slug"] == "published-post"
    assert data["items"][0]["status"] == "PUBLISHED"


def test_get_article_by_slug(client, db_session):
    cat = db_session.query(Category).first()
    author = db_session.query(User).first()

    pub_art = Article(
        title="Deep Learning Breakthroughs",
        slug="deep-learning-breakthroughs",
        excerpt="Breakthroughs in DL",
        content_markdown="## Breakthroughs\n\nFull analysis of neural networks.",
        status=ArticleStatus.PUBLISHED,
        published_at=datetime.now(timezone.utc),
        category_id=cat.id,
        author_id=author.id,
        reading_time_minutes=2,
    )
    source = Source(
        article=pub_art,
        title="Original Paper",
        publisher="Nature",
        url="https://nature.com/example",
    )
    db_session.add(pub_art)
    db_session.add(source)
    db_session.commit()

    res = client.get("/api/articles/deep-learning-breakthroughs")
    assert res.status_code == 200
    data = res.json()
    assert data["title"] == "Deep Learning Breakthroughs"
    assert len(data["sources"]) == 1
    assert data["sources"][0]["title"] == "Original Paper"
    assert data["category"]["slug"] == "technology"

    # Non-existent slug returns 404
    res_404 = client.get("/api/articles/non-existent-slug")
    assert res_404.status_code == 404


def test_get_latest_articles(client, db_session):
    cat = db_session.query(Category).first()
    author = db_session.query(User).first()

    now = datetime.now(timezone.utc)
    for i in range(7):
        art = Article(
            title=f"Article {i}",
            slug=f"article-{i}",
            content_markdown=f"Content for article {i}",
            status=ArticleStatus.PUBLISHED,
            published_at=now - timedelta(days=i),
            category_id=cat.id,
            author_id=author.id,
        )
        db_session.add(art)
    db_session.commit()

    res = client.get("/api/articles/latest?limit=5")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 5
    assert data[0]["slug"] == "article-0"


def test_get_articles_by_category(client, db_session):
    cat = db_session.query(Category).first()
    author = db_session.query(User).first()

    art = Article(
        title="Tech Article",
        slug="tech-article",
        content_markdown="Content",
        status=ArticleStatus.PUBLISHED,
        published_at=datetime.now(timezone.utc),
        category_id=cat.id,
        author_id=author.id,
    )
    db_session.add(art)
    db_session.commit()

    res = client.get(f"/api/articles/category/{cat.slug}")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 1
    assert data["items"][0]["slug"] == "tech-article"


def test_get_articles_archive(client, db_session):
    author = db_session.query(User).first()
    cat = db_session.query(Category).first()

    date_2026_jan = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)
    date_2025_dec = datetime(2025, 12, 20, 12, 0, tzinfo=timezone.utc)

    art1 = Article(
        title="Jan 2026 Post",
        slug="jan-2026-post",
        content_markdown="Content",
        status=ArticleStatus.PUBLISHED,
        published_at=date_2026_jan,
        category_id=cat.id,
        author_id=author.id,
    )
    art2 = Article(
        title="Dec 2025 Post",
        slug="dec-2025-post",
        content_markdown="Content",
        status=ArticleStatus.PUBLISHED,
        published_at=date_2025_dec,
        category_id=cat.id,
        author_id=author.id,
    )
    db_session.add_all([art1, art2])
    db_session.commit()

    res = client.get("/api/articles/archive")
    assert res.status_code == 200
    data = res.json()
    assert len(data) >= 2
    years = [item["year"] for item in data]
    assert 2026 in years
    assert 2025 in years


def test_get_article_titles(client, db_session):
    cat = db_session.query(Category).first()
    author = db_session.query(User).first()
    art = Article(
        title="Lightweight Title Post",
        slug="lightweight-title-post",
        content_markdown="Full body markdown",
        status=ArticleStatus.PUBLISHED,
        category_id=cat.id,
        author_id=author.id,
    )
    db_session.add(art)
    db_session.commit()

    res = client.get("/api/articles/titles?limit=10")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert any(item["slug"] == "lightweight-title-post" for item in data)
    assert "content_markdown" not in data[0]

