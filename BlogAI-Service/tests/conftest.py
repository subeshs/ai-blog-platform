import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.models.topic import CachedTopic
from app.models.scheduler import SchedulerConfig
from app.auth import get_current_auth
from app.main import app
import jwt
from datetime import datetime, timezone, timedelta
from app.config import settings

# In-memory SQLite for testing
TEST_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def valid_admin_token():
    payload = {
        "sub": "1",
        "role": "admin",
        "aud": "blog-platform",
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.effective_jwt_secret, algorithm="HS256")


@pytest.fixture(scope="function")
def auth_headers(valid_admin_token):
    return {"Authorization": f"Bearer {valid_admin_token}"}


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    def override_auth():
        return {"sub": "1", "role": "admin", "aud": "blog-platform"}

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_auth] = override_auth
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
