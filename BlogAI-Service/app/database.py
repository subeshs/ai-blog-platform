import logging
from contextlib import contextmanager
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import settings

logger = logging.getLogger("blog_ai_service.database")

db_url = settings.DATABASE_URL
if db_url.startswith("postgresql://"):
    db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)

is_sqlite = db_url.startswith("sqlite")
schema_name = None if is_sqlite else "ai"

connect_args = {"check_same_thread": False} if is_sqlite else {}

engine = create_engine(
    db_url,
    connect_args=connect_args,
    pool_pre_ping=True,
)


@event.listens_for(engine, "connect")
def configure_db_connection(dbapi_connection, connection_record):
    """Configure connection for SQLite (WAL mode) or PostgreSQL (search_path)."""
    try:
        cursor = dbapi_connection.cursor()
        if is_sqlite:
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.execute("PRAGMA busy_timeout=5000")
        else:
            cursor.execute("SET search_path TO ai, public")
        cursor.close()
    except Exception as exc:
        logger.debug("Failed configuring connection pragma/search_path: %s", exc)


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


if schema_name:
    Base.metadata.schema = schema_name


@contextmanager
def get_db_context():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db():
    with get_db_context() as db:
        yield db


def init_db():
    from app.models.topic import CachedTopic
    from app.models.scheduler import SchedulerConfig, JobExecutionLog

    if schema_name:
        try:
            with engine.begin() as conn:
                conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema_name};"))
            logger.info("Ensured dedicated '%s' schema exists in PostgreSQL", schema_name)
        except Exception as exc:
            logger.warning("Could not execute CREATE SCHEMA IF NOT EXISTS: %s", exc)

    Base.metadata.create_all(bind=engine)
    logger.info("Initialized AI service tables in schema: %s", schema_name or "default")
