from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.category import Category
from app.models.article import Article, ArticleStatus
from app.schemas.category import CategoryResponse

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=List[CategoryResponse])
def get_categories(db: Session = Depends(get_db)):
    """List all categories with published article count."""
    # Subquery or outerjoin to count published articles per category
    categories = db.query(Category).order_by(Category.name).all()
    
    # Calculate published article count for each
    counts = dict(
        db.query(Article.category_id, func.count(Article.id))
        .filter(Article.status == ArticleStatus.PUBLISHED)
        .group_by(Article.category_id)
        .all()
    )

    result = []
    for cat in categories:
        res = CategoryResponse.model_validate(cat)
        res.article_count = counts.get(cat.id, 0)
        result.append(res)

    return result


@router.get("/{slug}", response_model=CategoryResponse)
def get_category_by_slug(slug: str, db: Session = Depends(get_db)):
    """Retrieve category detail by slug."""
    category = db.query(Category).filter(Category.slug == slug).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category '{slug}' not found",
        )

    count = (
        db.query(func.count(Article.id))
        .filter(
            Article.category_id == category.id,
            Article.status == ArticleStatus.PUBLISHED,
        )
        .scalar()
    )

    res = CategoryResponse.model_validate(category)
    res.article_count = count or 0
    return res
