"""Simple token auth for Stage 2.

Hardcoded user for now. A real user table comes in a later stage.
"""
from __future__ import annotations

import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

# Hardcoded Stage 2 user. Replace with a user table later.
_USERS = {
    "admin": "admin123",
}

# In-memory token store: token -> username
_tokens: dict[str, str] = {}

_bearer = HTTPBearer(auto_error=False)


def login(username: str, password: str) -> str:
    """Return a token if credentials are valid, else raise 401."""
    if _USERS.get(username) != password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = secrets.token_urlsafe(32)
    _tokens[token] = username
    return token


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> str:
    """Dependency: require a valid Bearer token."""
    if creds is None or creds.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
        )
    username = _tokens.get(creds.credentials)
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    return username


def reset_tokens() -> None:
    """Clear all tokens. For tests only."""
    _tokens.clear()