from typing import Optional, List
from datetime import datetime
from collections import defaultdict
import calendar
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, func, or_
from app.database import get_db
from app.models.article import Article, ArticleStatus, Source
from app.models.category import Category
from app.models.tag import Tag
from app.schemas.article import (
    ArticleListResponse,
    ArticleDetailResponse,
    ArchiveYearGroup,
    ArchiveMonthGroup,
)
from app.schemas.common import PaginatedResponse
from app.services.article_service import get_related_articles

router = APIRouter(prefix="/articles", tags=["articles"])


@router.get("", response_model=PaginatedResponse[ArticleListResponse])
def get_published_articles(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
    category_slug: Optional[str] = Query(None, description="Filter by category slug"),
    tag_slug: Optional[str] = Query(None, description="Filter by tag slug"),
    search: Optional[str] = Query(None, description="Search in title or excerpt"),
    db: Session = Depends(get_db),
):
    """Retrieve paginated published articles with optional category, tag, or search filtering."""
    query = (
        db.query(Article)
        .options(
            joinedload(Article.category),
            joinedload(Article.tags),
            joinedload(Article.author),
        )
        .filter(Article.status == ArticleStatus.PUBLISHED)
    )

    if category_slug:
        query = query.join(Article.category).filter(Category.slug == category_slug)

    if tag_slug:
        query = query.join(Article.tags).filter(Tag.slug == tag_slug)

    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            or_(
                Article.title.ilike(search_pattern),
                Article.excerpt.ilike(search_pattern),
            )
        )

    total = query.count()
    total_pages = max(1, (total + page_size - 1) // page_size)
    offset = (page - 1) * page_size

    articles = (
        query.order_by(desc(Article.published_at), desc(Article.id))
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


@router.get("/latest", response_model=List[ArticleListResponse])
def get_latest_articles(
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    """Get the most recent published articles."""
    articles = (
        db.query(Article)
        .options(
            joinedload(Article.category),
            joinedload(Article.tags),
            joinedload(Article.author),
        )
        .filter(Article.status == ArticleStatus.PUBLISHED)
        .order_by(desc(Article.published_at), desc(Article.id))
        .limit(limit)
        .all()
    )
    return articles


@router.get("/archive", response_model=List[ArchiveYearGroup])
def get_articles_archive(db: Session = Depends(get_db)):
    """Group all published articles chronologically by Year and Month."""
    articles = (
        db.query(Article)
        .options(
            joinedload(Article.category),
            joinedload(Article.tags),
            joinedload(Article.author),
        )
        .filter(Article.status == ArticleStatus.PUBLISHED)
        .order_by(desc(Article.published_at), desc(Article.id))
        .all()
    )

    # Group by year -> month
    # structure: { year: { month_num: [articles] } }
    grouped = defaultdict(lambda: defaultdict(list))
    for art in articles:
        if art.published_at:
            year = art.published_at.year
            month = art.published_at.month
        else:
            year = art.created_at.year
            month = art.created_at.month
        grouped[year][month].append(art)

    result: List[ArchiveYearGroup] = []
    # Sort years descending
    for year in sorted(grouped.keys(), reverse=True):
        year_months = grouped[year]
        months_list: List[ArchiveMonthGroup] = []
        year_total = 0

        # Sort months descending
        for month_num in sorted(year_months.keys(), reverse=True):
            month_articles = year_months[month_num]
            month_count = len(month_articles)
            year_total += month_count
            month_name = calendar.month_name[month_num]

            months_list.append(
                ArchiveMonthGroup(
                    month_name=month_name,
                    month_number=month_num,
                    count=month_count,
                    articles=month_articles,
                )
            )

        result.append(
            ArchiveYearGroup(
                year=year,
                count=year_total,
                months=months_list,
            )
        )

    return result


@router.get("/category/{slug}", response_model=PaginatedResponse[ArticleListResponse])
def get_articles_by_category(
    slug: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Retrieve published articles belonging to a specific category slug."""
    category = db.query(Category).filter(Category.slug == slug).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category '{slug}' not found",
        )

    query = (
        db.query(Article)
        .options(
            joinedload(Article.category),
            joinedload(Article.tags),
            joinedload(Article.author),
        )
        .filter(
            Article.status == ArticleStatus.PUBLISHED,
            Article.category_id == category.id,
        )
    )

    total = query.count()
    total_pages = max(1, (total + page_size - 1) // page_size)
    offset = (page - 1) * page_size

    articles = (
        query.order_by(desc(Article.published_at), desc(Article.id))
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


@router.get("/titles")
def get_article_titles(
    limit: int = Query(300, ge=1, le=1000, description="Max titles to retrieve"),
    db: Session = Depends(get_db),
):
    """Ultra-lightweight endpoint for AI deduplication. Returns only id, title, slug, and status."""
    rows = (
        db.query(Article.id, Article.title, Article.slug, Article.status)
        .order_by(desc(Article.id))
        .limit(limit)
        .all()
    )
    return [
        {"id": r[0], "title": r[1], "slug": r[2], "status": r[3].value}
        for r in rows
    ]


@router.get("/{slug}", response_model=ArticleDetailResponse)
def get_article_by_slug(slug: str, db: Session = Depends(get_db)):
    """Retrieve full details of a published article by slug, including related articles."""
    article = (
        db.query(Article)
        .options(
            joinedload(Article.category),
            joinedload(Article.tags),
            joinedload(Article.author),
            joinedload(Article.sources),
        )
        .filter(
            Article.slug == slug,
            Article.status == ArticleStatus.PUBLISHED,
        )
        .first()
    )

    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Article with slug '{slug}' not found or not published",
        )

    # Fetch 3 related articles
    related = get_related_articles(db, article, limit=3)
    
    # Construct response
    data = ArticleDetailResponse.model_validate(article)
    data.related_articles = [ArticleListResponse.model_validate(r) for r in related]
    return data
