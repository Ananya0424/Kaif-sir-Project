from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db

bearer_scheme = HTTPBearer(auto_error=False)

# Simple in-memory revoked token JTI set for explicit logout within process lifecycle
_REVOKED_TOKENS: set[str] = set()


def hash_secret(plain_text: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_text.encode("utf-8"), salt).decode("utf-8")


def verify_secret(plain_text: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain_text.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def create_access_token(
    subject: str,
    role: str,
    extra_claims: Optional[Dict[str, Any]] = None,
    expires_minutes: Optional[int] = None,
) -> str:
    settings = get_settings()
    ttl = expires_minutes or (
        settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        if role == "parent"
        else settings.CHILD_SESSION_EXPIRE_MINUTES
    )
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "sub": subject,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl)).timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    if token in _REVOKED_TOKENS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been logged out. Please sign in again.",
        )
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please sign in again.",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )


def revoke_token(token: str) -> None:
    _REVOKED_TOKENS.add(token)


class AuthActor:
    def __init__(
        self,
        role: str,
        parent_id: str,
        child_id: Optional[str] = None,
        device_id: Optional[str] = None,
        raw_token: str = "",
    ):
        self.role = role
        self.parent_id = parent_id
        self.child_id = child_id
        self.device_id = device_id
        self.raw_token = raw_token


def get_current_actor(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> AuthActor:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    payload = decode_token(credentials.credentials)
    role = payload.get("role")
    if role == "parent":
        return AuthActor(
            role="parent",
            parent_id=str(payload["sub"]),
            raw_token=credentials.credentials,
        )
    if role == "child":
        return AuthActor(
            role="child",
            parent_id=str(payload["parent_id"]),
            child_id=str(payload["sub"]),
            device_id=payload.get("device_id"),
            raw_token=credentials.credentials,
        )
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Unsupported session role.",
    )


def get_current_parent(
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    from app.models.models import Parent

    if actor.role != "parent":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Parent authentication is required for this area.",
        )
    parent = db.query(Parent).filter(Parent.id == actor.parent_id).first()
    if not parent:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Parent account not found.",
        )
    return parent


def assert_child_access(actor: AuthActor, target_child_id: str, db: Session):
    """Strictly enforces child data isolation on the backend."""
    from app.models.models import Child

    child = db.query(Child).filter(Child.id == target_child_id).first()
    if not child:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Child profile not found.",
        )
    if actor.role == "child":
        if actor.child_id != child.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: child session cannot access another child's data.",
            )
    elif actor.role == "parent":
        if child.parent_id != actor.parent_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: child does not belong to this parent account.",
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized actor.",
        )
    return child
