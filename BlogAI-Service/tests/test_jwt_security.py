import pytest
import jwt
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.main import app
from app.config import settings
from app.client.blog_client import blog_client
from app.auth import decode_jwt, verify_ws_token


@pytest.fixture
def unauthenticated_client(db_session):
    """TestClient without any auth dependency overrides."""
    with TestClient(app) as test_client:
        yield test_client


def test_health_check_remains_public(unauthenticated_client):
    """Health check must be accessible without any token for uptime probes."""
    res = unauthenticated_client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


def test_unauthenticated_request_rejected(unauthenticated_client):
    """Endpoints protected by get_current_auth must return 401 when no token is passed."""
    res = unauthenticated_client.get("/api/scheduler/config")
    assert res.status_code == 401
    assert "Bearer" in res.headers.get("WWW-Authenticate", "")


def test_invalid_token_signature_rejected(unauthenticated_client):
    """Tokens signed with the wrong secret key must be rejected with 401."""
    fake_token = jwt.encode(
        {"sub": "1", "role": "admin", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
        "completely-wrong-secret-key-12345",
        algorithm="HS256",
    )
    res = unauthenticated_client.get(
        "/api/scheduler/config",
        headers={"Authorization": f"Bearer {fake_token}"},
    )
    assert res.status_code == 401
    assert "Invalid authentication token signature" in res.json()["detail"]


def test_expired_token_rejected(unauthenticated_client):
    """Expired tokens must be rejected with 401."""
    expired_token = jwt.encode(
        {"sub": "1", "role": "admin", "exp": datetime.now(timezone.utc) - timedelta(seconds=10)},
        settings.effective_jwt_secret,
        algorithm="HS256",
    )
    res = unauthenticated_client.get(
        "/api/scheduler/config",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert res.status_code == 401
    assert "expired" in res.json()["detail"].lower()


def test_unauthorized_role_rejected(unauthenticated_client):
    """Tokens with unauthorized roles (e.g. reader) must be rejected with 403."""
    reader_token = jwt.encode(
        {"sub": "42", "role": "reader", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
        settings.effective_jwt_secret,
        algorithm="HS256",
    )
    res = unauthenticated_client.get(
        "/api/scheduler/config",
        headers={"Authorization": f"Bearer {reader_token}"},
    )
    assert res.status_code == 403
    assert "Role 'reader' is not authorized" in res.json()["detail"]


def test_valid_admin_token_accepted(unauthenticated_client):
    """Valid Admin JWT from Web UI must be accepted with 200 OK."""
    admin_token = jwt.encode(
        {
            "sub": "1",
            "role": "admin",
            "aud": "blog-platform",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
            "iat": datetime.now(timezone.utc),
        },
        settings.effective_jwt_secret,
        algorithm="HS256",
    )
    res = unauthenticated_client.get(
        "/api/scheduler/config",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200
    assert "is_enabled" in res.json()


def test_valid_m2m_token_accepted(unauthenticated_client):
    """Valid M2M Service JWT from Core Backend or Daemons must be accepted with 200 OK."""
    m2m_token = blog_client.get_m2m_token()
    res = unauthenticated_client.get(
        "/api/scheduler/config",
        headers={"Authorization": f"Bearer {m2m_token}"},
    )
    assert res.status_code == 200
    assert "is_enabled" in res.json()


def test_m2m_token_generation_properties():
    """Verify that minted M2M tokens adhere to short-lived and scoped specifications."""
    token = blog_client.get_m2m_token()
    payload = decode_jwt(token)

    assert payload["sub"] == "service:blog-ai"
    assert payload["role"] == "service"
    assert payload["iss"] == "blog-ai-service"
    assert payload["aud"] == "blog-core-backend"
    assert "jti" in payload
    assert isinstance(payload["scopes"], list)
    assert "articles:write" in payload["scopes"]
    assert "categories:read" in payload["scopes"]

    # Verify short lifespan (< 16 minutes)
    remaining_seconds = payload["exp"] - payload["iat"]
    assert 800 <= remaining_seconds <= 900


def test_websocket_handshake_rejection_without_token(unauthenticated_client):
    """Unauthenticated WebSocket connection attempts must be closed immediately."""
    with pytest.raises(Exception):
        with unauthenticated_client.websocket_connect("/ws/notifications"):
            pass


def test_websocket_handshake_accepted_with_token(unauthenticated_client):
    """Authenticated WebSocket connection attempts must be accepted."""
    admin_token = jwt.encode(
        {
            "sub": "1",
            "role": "admin",
            "aud": "blog-platform",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
            "iat": datetime.now(timezone.utc),
        },
        settings.effective_jwt_secret,
        algorithm="HS256",
    )
    with unauthenticated_client.websocket_connect(f"/ws/notifications?token={admin_token}") as ws:
        msg = ws.receive_text()
        assert "connected" in msg
        ws.send_text("ping")
        pong = ws.receive_text()
        assert "pong" in pong


def test_production_security_guard():
    """validate_security must raise an exception if default development secret is used in production."""
    orig_env = settings.ENVIRONMENT
    try:
        settings.ENVIRONMENT = "production"
        with pytest.raises(RuntimeError) as exc_info:
            settings.validate_security()
        assert "Default development JWT secret key detected in production mode" in str(exc_info.value)
    finally:
        settings.ENVIRONMENT = orig_env
