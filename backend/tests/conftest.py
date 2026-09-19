import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.user import User
from app.models.category import Category
from app.models.tag import Tag

from app.services.auth_service import hash_password, create_access_token

# SQLite in-memory for lightning fast, isolated testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh in-memory database for each test."""
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    
    # Create default test user
    user = User(email="test@example.com", password_hash=hash_password("admin12345"), role="admin")
    session.add(user)
    
    # Create default category and tag
    cat = Category(name="Technology", slug="technology", description="Tech news")
    session.add(cat)
    
    tag = Tag(name="Python", slug="python")
    session.add(tag)
    
    session.commit()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Override get_db dependency to use the test database session."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def admin_token(db_session):
    """Generate a valid JWT token for the admin user."""
    user = db_session.query(User).filter(User.email == "test@example.com").first()
    return create_access_token(data={"sub": str(user.id), "email": user.email, "role": user.role})


@pytest.fixture(scope="function")
def admin_client(client, admin_token):
    """TestClient pre-configured with Authorization Bearer header."""
    client.headers["Authorization"] = f"Bearer {admin_token}"
    return client

