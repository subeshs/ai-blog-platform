from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.tag import Tag
from app.models.article import Article, ArticleStatus, article_tags
from app.schemas.tag import TagResponse

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("", response_model=List[TagResponse])
def get_tags(db: Session = Depends(get_db)):
    """List all tags with published article count."""
    tags = db.query(Tag).order_by(Tag.name).all()

    # Count published articles per tag
    counts = dict(
        db.query(article_tags.c.tag_id, func.count(Article.id))
        .join(Article, Article.id == article_tags.c.article_id)
        .filter(Article.status == ArticleStatus.PUBLISHED)
        .group_by(article_tags.c.tag_id)
        .all()
    )

    result = []
    for tag in tags:
        res = TagResponse.model_validate(tag)
        res.article_count = counts.get(tag.id, 0)
        result.append(res)

    return result


@router.get("/{slug}", response_model=TagResponse)
def get_tag_by_slug(slug: str, db: Session = Depends(get_db)):
    """Retrieve tag detail by slug."""
    tag = db.query(Tag).filter(Tag.slug == slug).first()
    if not tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tag '{slug}' not found",
        )

    count = (
        db.query(func.count(Article.id))
        .join(article_tags, Article.id == article_tags.c.article_id)
        .filter(
            article_tags.c.tag_id == tag.id,
            Article.status == ArticleStatus.PUBLISHED,
        )
        .scalar()
    )

    res = TagResponse.model_validate(tag)
    res.article_count = count or 0
    return res
