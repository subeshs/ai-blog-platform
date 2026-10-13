import logging
from typing import Optional, Dict, Any
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.config import settings

logger = logging.getLogger("blog_ai_service.auth")

security = HTTPBearer(auto_error=False)

ALLOWED_AUDIENCES = {"blog-platform", "blog-core-backend", "blog-ai-service"}
ALLOWED_ROLES = {"admin", "service"}


def decode_jwt(token: str) -> Dict[str, Any]:
    """
    Cryptographically verify and decode a JWT Bearer token using the shared secret.
    Enforces expiration, audience, and algorithm constraints.
    """
    if not token or not isinstance(token, str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        # Decode token with algorithm and expiration verification
        payload = jwt.decode(
            token,
            settings.effective_jwt_secret,
            algorithms=["HS256"],
            options={"verify_aud": False},  # Custom multi-audience validation below
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired",
            headers={"WWW-Authenticate": "Bearer error=\"invalid_token\", error_description=\"expired\""},
        )
    except (jwt.PyJWTError, Exception) as exc:
        logger.debug("JWT decode failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token signature",
            headers={"WWW-Authenticate": "Bearer error=\"invalid_token\""},
        )

    # Audience verification (if audience is specified in claims)
    token_aud = payload.get("aud")
    if token_aud and token_aud not in ALLOWED_AUDIENCES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Token audience '{token_aud}' is not authorized for this service",
        )

    return payload


def get_current_auth(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Dict[str, Any]:
    """
    FastAPI dependency that enforces authentication across AI service endpoints.
    Accepts valid User Admin JWTs (from Web UI) and M2M Service JWTs (from Core Backend / Daemons).
    """
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token required in Authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_jwt(credentials.credentials)

    role = payload.get("role")
    # Require either explicit 'admin' / 'service' role, or an authenticated user id ('sub')
    if role and role not in ALLOWED_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{role}' is not authorized. Must be 'admin' or 'service'.",
        )

    if not role and not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed token: missing subject (sub) or role claim",
        )

    return payload


def verify_ws_token(token: Optional[str]) -> Optional[Dict[str, Any]]:
    """
    Validate a WebSocket connection handshake token.
    Returns decoded claims if authorized, or None if rejected.
    """
    if not token:
        return None

    try:
        payload = decode_jwt(token)
        role = payload.get("role")
        if role and role not in ALLOWED_ROLES:
            return None
        return payload
    except HTTPException:
        return None
    except Exception as exc:
        logger.debug("WebSocket handshake token validation error: %s", exc)
        return None
