from typing import Optional, List
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, or_, func
from app.database import get_db
from app.models.article import Article, ArticleStatus, Source, article_tags
from app.models.category import Category
from app.models.tag import Tag
from app.models.user import User
from app.schemas.article import (
    ArticleCreate,
    ArticleUpdate,
    ArticleListResponse,
    ArticleDetailResponse,
)
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryResponse
from app.schemas.tag import TagCreate, TagResponse
from app.schemas.auth import UserResponse
from app.schemas.common import PaginatedResponse
from app.services.article_service import (
    generate_unique_slug,
    calculate_reading_time,
    generate_excerpt,
)
from app.routers.auth import get_current_admin, require_scope

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(get_current_admin)],
)


# -------------------------------------------------------------
# Admin Stats Dashboard
# -------------------------------------------------------------
@router.get("/stats")
def get_admin_stats(db: Session = Depends(get_db)):
    """Get statistics for the admin dashboard."""
    total_articles = db.query(func.count(Article.id)).scalar() or 0
    published_count = db.query(func.count(Article.id)).filter(Article.status == ArticleStatus.PUBLISHED).scalar() or 0
    draft_count = db.query(func.count(Article.id)).filter(Article.status == ArticleStatus.DRAFT).scalar() or 0
    ai_draft_count = db.query(func.count(Article.id)).filter(Article.status == ArticleStatus.AI_DRAFT).scalar() or 0
    archived_count = db.query(func.count(Article.id)).filter(Article.status == ArticleStatus.ARCHIVED).scalar() or 0
    categories_count = db.query(func.count(Category.id)).scalar() or 0
    tags_count = db.query(func.count(Tag.id)).scalar() or 0
    users_count = db.query(func.count(User.id)).scalar() or 0

    return {
        "total_articles": total_articles,
        "published_articles": published_count,
        "draft_articles": draft_count,
        "ai_draft_articles": ai_draft_count,
        "archived_articles": archived_count,
        "total_categories": categories_count,
        "total_tags": tags_count,
        "total_users": users_count,
    }


# -------------------------------------------------------------
# Admin Users Endpoints
# -------------------------------------------------------------
@router.get(
    "/users",
    response_model=List[UserResponse],
    dependencies=[Depends(require_scope("users:read"))],
)
def admin_get_users(db: Session = Depends(get_db)):
    """List all registered editorial users and administrators."""
    users = db.query(User).order_by(User.id.asc()).all()
    return users


# -------------------------------------------------------------
# Admin Articles Endpoints
# -------------------------------------------------------------
@router.get("/articles", response_model=PaginatedResponse[ArticleListResponse])
def admin_get_articles(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status_filter: Optional[ArticleStatus] = Query(None, alias="status"),
    category_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """List all articles with optional status and text search filtering."""
    query = (
        db.query(Article)
        .options(
            joinedload(Article.category),
            joinedload(Article.tags),
            joinedload(Article.author),
        )
    )

    if status_filter:
        query = query.filter(Article.status == status_filter)

    if category_id:
        query = query.filter(Article.category_id == category_id)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Article.title.ilike(pattern),
                Article.excerpt.ilike(pattern),
                Article.slug.ilike(pattern),
            )
        )

    total = query.count()
    total_pages = max(1, (total + page_size - 1) // page_size)
    offset = (page - 1) * page_size

    articles = (
        query.order_by(desc(Article.updated_at), desc(Article.id))
        .offset(offset)
        .limit(page_size)
        .all()
    )

    return PaginatedResponse(
        items=articles,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/articles/{article_id}", response_model=ArticleDetailResponse)
def admin_get_article_by_id(article_id: int, db: Session = Depends(get_db)):
    """Retrieve full article by ID for the admin editor."""
    article = (
        db.query(Article)
        .options(
            joinedload(Article.category),
            joinedload(Article.tags),
            joinedload(Article.author),
            joinedload(Article.sources),
        )
        .filter(Article.id == article_id)
        .first()
    )

    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Article with id {article_id} not found",
        )

    return article


@router.post("/articles", response_model=ArticleDetailResponse, status_code=status.HTTP_201_CREATED)
def admin_create_article(payload: ArticleCreate, db: Session = Depends(get_db)):
    """Create a new article."""
    # Generate unique slug
    base_slug_source = payload.slug.strip() if payload.slug and payload.slug.strip() else payload.title
    unique_slug = generate_unique_slug(db, base_slug_source, Article)

    # Calculate reading time and excerpt if not given
    reading_time = calculate_reading_time(payload.content_markdown)
    excerpt = payload.excerpt.strip() if payload.excerpt and payload.excerpt.strip() else generate_excerpt(payload.content_markdown)

    # Ensure author exists (default to first admin/user or create default author)
    default_author = db.query(User).first()
    if not default_author:
        default_author = User(
            email="editor@blogplatform.local",
            password_hash="pbkdf2_sha256$default_hash",
            role="admin",
        )
        db.add(default_author)
        db.commit()
        db.refresh(default_author)

    published_at = datetime.now(timezone.utc) if payload.status == ArticleStatus.PUBLISHED else None

    new_article = Article(
        title=payload.title,
        slug=unique_slug,
        excerpt=excerpt,
        content_markdown=payload.content_markdown,
        hero_image_url=payload.hero_image_url,
        hero_image_alt=payload.hero_image_alt,
        hero_image_prompt=payload.hero_image_prompt,
        category_id=payload.category_id,
        author_id=default_author.id,
        status=payload.status,
        published_at=published_at,
        reading_time_minutes=reading_time,
        seo_title=payload.seo_title or payload.title,
        seo_description=payload.seo_description or excerpt,
        canonical_url=payload.canonical_url,
    )

    # Attach tags if provided by ID or name
    assigned_tags = []
    if payload.tag_ids:
        tags = db.query(Tag).filter(Tag.id.in_(payload.tag_ids)).all()
        assigned_tags.extend(tags)

    if payload.tag_names:
        for name in payload.tag_names:
            name_clean = name.strip()
            if not name_clean:
                continue
            tag = db.query(Tag).filter(Tag.name.ilike(name_clean)).first()
            if not tag:
                base_tag_slug = generate_unique_slug(db, name_clean, Tag)
                tag = Tag(name=name_clean, slug=base_tag_slug)
                db.add(tag)
                db.flush()
            if tag not in assigned_tags:
                assigned_tags.append(tag)

    if assigned_tags:
        new_article.tags = assigned_tags

    # Add sources if provided
    if payload.sources:
        for s in payload.sources:
            source = Source(
                title=s.title,
                publisher=s.publisher,
                url=s.url,
                published_at=s.published_at,
            )
            new_article.sources.append(source)

    db.add(new_article)
    db.commit()
    db.refresh(new_article)

    # Eagerly load relationships before returning
    return (
        db.query(Article)
        .options(
            joinedload(Article.category),
            joinedload(Article.tags),
            joinedload(Article.author),
            joinedload(Article.sources),
        )
        .filter(Article.id == new_article.id)
        .first()
    )


@router.put("/articles/{article_id}", response_model=ArticleDetailResponse)
def admin_update_article(
    article_id: int,
    payload: ArticleUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing article."""
    article = (
        db.query(Article)
        .options(
            joinedload(Article.category),
            joinedload(Article.tags),
            joinedload(Article.author),
            joinedload(Article.sources),
        )
        .filter(Article.id == article_id)
        .first()
    )

    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Article with id {article_id} not found",
        )

    # Update basic fields if provided
    if payload.title is not None:
        article.title = payload.title

    if payload.slug is not None and payload.slug.strip():
        article.slug = generate_unique_slug(db, payload.slug.strip(), Article, current_id=article.id)
    elif payload.title is not None and not article.slug:
        article.slug = generate_unique_slug(db, payload.title, Article, current_id=article.id)

    if payload.content_markdown is not None:
        article.content_markdown = payload.content_markdown
        article.reading_time_minutes = calculate_reading_time(payload.content_markdown)
        if payload.excerpt is None and not article.excerpt:
            article.excerpt = generate_excerpt(payload.content_markdown)

    if payload.excerpt is not None:
        article.excerpt = payload.excerpt

    if payload.hero_image_url is not None:
        article.hero_image_url = payload.hero_image_url

    if payload.hero_image_alt is not None:
        article.hero_image_alt = payload.hero_image_alt

    if payload.hero_image_prompt is not None:
        article.hero_image_prompt = payload.hero_image_prompt

    if payload.category_id is not None:
        article.category_id = payload.category_id

    if payload.seo_title is not None:
        article.seo_title = payload.seo_title

    if payload.seo_description is not None:
        article.seo_description = payload.seo_description

    if payload.canonical_url is not None:
        article.canonical_url = payload.canonical_url

    # Status transition
    if payload.status is not None:
        if payload.status == ArticleStatus.PUBLISHED and article.status != ArticleStatus.PUBLISHED:
            if not article.published_at:
                article.published_at = datetime.now(timezone.utc)
        article.status = payload.status

    # Update tags if provided by ID or name
    if payload.tag_ids is not None or payload.tag_names is not None:
        updated_tags = []
        if payload.tag_ids is not None:
            updated_tags.extend(db.query(Tag).filter(Tag.id.in_(payload.tag_ids)).all())
        if payload.tag_names is not None:
            for name in payload.tag_names:
                name_clean = name.strip()
                if not name_clean:
                    continue
                tag = db.query(Tag).filter(Tag.name.ilike(name_clean)).first()
                if not tag:
                    base_tag_slug = generate_unique_slug(db, name_clean, Tag)
                    tag = Tag(name=name_clean, slug=base_tag_slug)
                    db.add(tag)
                    db.flush()
                if tag not in updated_tags:
                    updated_tags.append(tag)
        article.tags = updated_tags

    # Update sources if provided
    if payload.sources is not None:
        # Remove existing sources
        db.query(Source).filter(Source.article_id == article.id).delete()
        for s in payload.sources:
            source = Source(
                article_id=article.id,
                title=s.title,
                publisher=s.publisher,
                url=s.url,
                published_at=s.published_at,
            )
            db.add(source)

    article.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(article)

    return (
        db.query(Article)
        .options(
            joinedload(Article.category),
            joinedload(Article.tags),
            joinedload(Article.author),
            joinedload(Article.sources),
        )
        .filter(Article.id == article.id)
        .first()
    )


@router.delete("/articles/{article_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_article(article_id: int, db: Session = Depends(get_db)):
    """Permanently delete an article."""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Article with id {article_id} not found",
        )

    db.delete(article)
    db.commit()
    return None


@router.post("/articles/{article_id}/publish", response_model=ArticleDetailResponse)
def admin_publish_article(article_id: int, db: Session = Depends(get_db)):
    """Publish an article."""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Article with id {article_id} not found",
        )

    article.status = ArticleStatus.PUBLISHED
    if not article.published_at:
        article.published_at = datetime.now(timezone.utc)
    article.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(article)

    return (
        db.query(Article)
        .options(
            joinedload(Article.category),
            joinedload(Article.tags),
            joinedload(Article.author),
            joinedload(Article.sources),
        )
        .filter(Article.id == article.id)
        .first()
    )


@router.post("/articles/{article_id}/archive", response_model=ArticleDetailResponse)
def admin_archive_article(article_id: int, db: Session = Depends(get_db)):
    """Archive an article."""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Article with id {article_id} not found",
        )

    article.status = ArticleStatus.ARCHIVED
    article.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(article)

    return (
        db.query(Article)
        .options(
            joinedload(Article.category),
            joinedload(Article.tags),
            joinedload(Article.author),
            joinedload(Article.sources),
        )
        .filter(Article.id == article.id)
        .first()
    )


# -------------------------------------------------------------
# Admin Category CRUD
# -------------------------------------------------------------
@router.post("/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def admin_create_category(payload: CategoryCreate, db: Session = Depends(get_db)):
    """Create a new category."""
    base_slug = payload.slug.strip() if payload.slug and payload.slug.strip() else payload.name
    unique_slug = generate_unique_slug(db, base_slug, Category)

    # Check duplicate name
    existing_name = db.query(Category).filter(Category.name.ilike(payload.name)).first()
    if existing_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category with name '{payload.name}' already exists",
        )

    category = Category(
        name=payload.name,
        slug=unique_slug,
        description=payload.description,
    )
    db.add(category)
    db.commit()
    db.refresh(category)

    res = CategoryResponse.model_validate(category)
    res.article_count = 0
    return res


@router.put("/categories/{category_id}", response_model=CategoryResponse)
def admin_update_category(
    category_id: int,
    payload: CategoryUpdate,
    db: Session = Depends(get_db),
):
    """Update a category."""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with id {category_id} not found",
        )

    if payload.name is not None:
        # Check duplicate name
        existing_name = (
            db.query(Category)
            .filter(Category.name.ilike(payload.name), Category.id != category_id)
            .first()
        )
        if existing_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Category with name '{payload.name}' already exists",
            )
        category.name = payload.name

    if payload.slug is not None and payload.slug.strip():
        category.slug = generate_unique_slug(db, payload.slug.strip(), Category, current_id=category.id)

    if payload.description is not None:
        category.description = payload.description

    db.commit()
    db.refresh(category)

    res = CategoryResponse.model_validate(category)
    res.article_count = db.query(func.count(Article.id)).filter(Article.category_id == category.id).scalar() or 0
    return res


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_category(category_id: int, db: Session = Depends(get_db)):
    """Delete a category."""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with id {category_id} not found",
        )

    # Detach articles from category before deleting
    db.query(Article).filter(Article.category_id == category_id).update({"category_id": None})
    db.delete(category)
    db.commit()
    return None


# -------------------------------------------------------------
# Admin Tag CRUD
# -------------------------------------------------------------
@router.post("/tags", response_model=TagResponse, status_code=status.HTTP_201_CREATED)
def admin_create_tag(payload: TagCreate, db: Session = Depends(get_db)):
    """Create a new tag."""
    base_slug = payload.slug.strip() if payload.slug and payload.slug.strip() else payload.name
    unique_slug = generate_unique_slug(db, base_slug, Tag)

    existing_name = db.query(Tag).filter(Tag.name.ilike(payload.name)).first()
    if existing_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tag with name '{payload.name}' already exists",
        )

    tag = Tag(name=payload.name, slug=unique_slug)
    db.add(tag)
    db.commit()
    db.refresh(tag)

    res = TagResponse.model_validate(tag)
    res.article_count = 0
    return res


@router.delete("/tags/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_tag(tag_id: int, db: Session = Depends(get_db)):
    """Delete a tag."""
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tag with id {tag_id} not found",
        )

    db.delete(tag)
    db.commit()
    return None
