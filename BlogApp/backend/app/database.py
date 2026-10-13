import os
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

logger = logging.getLogger("blog_app.database")

# Configure SQLite vs PostgreSQL connect args
connect_args = {}
db_url = settings.DATABASE_URL
if db_url.startswith("postgresql://"):
    db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)
elif db_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
    # If it's a relative path, resolve it relative to the backend directory
    if db_url.startswith("sqlite:///./") or db_url == "sqlite:///blog.db":
        backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        db_file = os.path.join(backend_dir, "blog.db")
        db_url = f"sqlite:///{db_file}"

engine = create_engine(
    db_url,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_migrations():
    """
    Run Alembic migrations programmatically up to 'head' on application startup.
    This provides an industry-standard, fully generic migration pipeline:
    - On fresh databases, executes all migrations in sequence (001 -> 002 -> ... -> head).
    - On established databases, checks alembic_version and runs any newly added revisions.
    """
    try:
        from alembic.config import Config
        from alembic import command

        backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        ini_path = os.path.join(backend_dir, "alembic.ini")
        if not os.path.exists(ini_path):
            logger.warning(f"alembic.ini not found at {ini_path}, falling back to metadata.create_all.")
            Base.metadata.create_all(bind=engine)
            return

        alembic_cfg = Config(ini_path)
        alembic_cfg.set_main_option("script_location", os.path.join(backend_dir, "alembic"))
        alembic_cfg.set_main_option("sqlalchemy.url", db_url)

        logger.info("Executing programmatic Alembic migration: upgrade head...")
        command.upgrade(alembic_cfg, "head")
        logger.info("Database schema successfully migrated to latest head revision.")
    except Exception as e:
        logger.error(f"Programmatic migration encountered an error: {e}", exc_info=True)
        Base.metadata.create_all(bind=engine)


