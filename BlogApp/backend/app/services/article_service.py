import re
from typing import Optional, List, Type
from slugify import slugify
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.article import Article, ArticleStatus


def generate_unique_slug(
    db: Session,
    base_text: str,
    model_class: Type,
    current_id: Optional[int] = None
) -> str:
    """Generate a URL-safe unique slug from a string, appending -1, -2, etc., on collision."""
    base_slug = slugify(base_text)
    if not base_slug:
        base_slug = "post"
    
    slug = base_slug
    counter = 1
    
    while True:
        query = db.query(model_class).filter(model_class.slug == slug)
        if current_id is not None:
            query = query.filter(model_class.id != current_id)
        
        exists = query.first()
        if not exists:
            return slug
        
        slug = f"{base_slug}-{counter}"
        counter += 1


def calculate_reading_time(markdown_content: str) -> int:
    """
    Calculate reading time in minutes based on average 200 words per minute.
    Strips markdown punctuation and code fences for accurate count.
    """
    if not markdown_content:
        return 1
    
    # Simple regex to remove code blocks and markdown symbols
    text = re.sub(r"```[\s\S]*?```", "", markdown_content)
    text = re.sub(r"`[^`]*`", "", text)
    text = re.sub(r"[#*_~>\-\[\]\(\)]", " ", text)
    
    words = text.split()
    word_count = len(words)
    
    minutes = max(1, round(word_count / 200))
    return minutes


def generate_excerpt(markdown_content: str, max_length: int = 180) -> str:
    """Generate a clean plaintext excerpt from the beginning of markdown content."""
    if not markdown_content:
        return ""
    
    # Strip headers, images, links, formatting
    text = re.sub(r"^#+\s+.*$", "", markdown_content, flags=re.MULTILINE)
    text = re.sub(r"!\[.*?\]\(.*?\)", "", text)
    text = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", text)
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"[*_~`>]", "", text)
    text = " ".join(text.split())
    
    if len(text) <= max_length:
        return text
    
    # Truncate at word boundary
    truncated = text[:max_length]
    last_space = truncated.rfind(" ")
    if last_space > 0:
        truncated = truncated[:last_space]
    return f"{truncated}..."


def get_related_articles(db: Session, article: Article, limit: int = 3) -> List[Article]:
    """
    Find related published articles based on category and tags.
    Falls back to recent published articles if none found.
    """
    query = db.query(Article).filter(
        Article.status == ArticleStatus.PUBLISHED,
        Article.id != article.id
    )
    
    # Prioritize same category
    if article.category_id:
        related = query.filter(Article.category_id == article.category_id).order_by(desc(Article.published_at)).limit(limit).all()
        if len(related) >= limit:
            return related
    else:
        related = []
    
    # Fill remaining from recent published articles
    existing_ids = [a.id for a in related] + [article.id]
    remaining_limit = limit - len(related)
    if remaining_limit > 0:
        more = (
            db.query(Article)
            .filter(
                Article.status == ArticleStatus.PUBLISHED,
                ~Article.id.in_(existing_ids)
            )
            .order_by(desc(Article.published_at))
            .limit(remaining_limit)
            .all()
        )
        related.extend(more)
        
    return related
