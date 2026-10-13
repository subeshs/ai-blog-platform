"""
Tests for dedicated PostgreSQL 'ai' schema isolation and SQLite fallback.
"""
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, Integer, String, create_engine
import pytest


def test_schema_name_logic_when_postgres():
    """Verify that a postgresql:// URL correctly activates the 'ai' schema namespace."""
    fake_pg_url = "postgresql://bloguser:blogsecret@localhost:5432/blogdb"
    is_sqlite = fake_pg_url.startswith("sqlite")
    schema_name = None if is_sqlite else "ai"
    
    assert schema_name == "ai"

    class CustomBase(DeclarativeBase):
        pass

    if schema_name:
        CustomBase.metadata.schema = schema_name

    class MockAiTopic(CustomBase):
        __tablename__ = "cached_topics"
        id = Column(Integer, primary_key=True)
        title = Column(String(100))

    assert MockAiTopic.__table__.schema == "ai"
    assert MockAiTopic.__table__.fullname == "ai.cached_topics"


def test_schema_name_logic_when_sqlite():
    """Verify that sqlite:/// URL leaves schema as None to prevent SQLite schema errors."""
    sqlite_url = "sqlite:///:memory:"
    is_sqlite = sqlite_url.startswith("sqlite")
    schema_name = None if is_sqlite else "ai"

    assert schema_name is None

    class CustomBase(DeclarativeBase):
        pass

    if schema_name:
        CustomBase.metadata.schema = schema_name

    class MockAiTopic(CustomBase):
        __tablename__ = "cached_topics"
        id = Column(Integer, primary_key=True)
        title = Column(String(100))

    assert MockAiTopic.__table__.schema is None
    assert MockAiTopic.__table__.fullname == "cached_topics"

    engine = create_engine(sqlite_url)
    CustomBase.metadata.create_all(bind=engine)
    # Ensure creation succeeds on SQLite without syntax errors
    assert True
