"""The login endpoint and the check that protects every other endpoint.

Every endpoint needs a valid token unless its path is listed in
``PUBLIC_PATHS``. A new endpoint is therefore protected by default.
"""

import hmac
import math
from datetime import datetime, timezone
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from app.auth.lockout import LoginThrottle
from app.auth.passwords import verify_password
from app.auth.tokens import create_token, verify_token
from app.config import Settings, load_settings

PUBLIC_PATHS = frozenset({"/health", "/auth/login"})

bearer_scheme = HTTPBearer(auto_error=False)
auth_router = APIRouter(tags=["auth"])


@lru_cache
def get_settings() -> Settings:
    """The settings, read once from the environment."""
    return load_settings()


@lru_cache
def get_throttle() -> LoginThrottle:
    """The single in-memory login throttle."""
    settings = get_settings()
    return LoginThrottle(
        max_attempts=settings.max_failed_attempts,
        lockout_minutes=settings.lockout_minutes,
    )


class LoginRequest(BaseModel):
    """Credentials sent to the login endpoint."""

    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class TokenResponse(BaseModel):
    """A token to send as ``Authorization: Bearer <token>``."""

    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int


def require_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str | None:
    """Reject a request without a valid token, except on public paths."""
    if request.url.path in PUBLIC_PATHS:
        return None

    settings = get_settings()
    username = None
    if credentials is not None:
        username = verify_token(credentials.credentials, settings.token_secret)
    if username is None or username != settings.username:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return username


@auth_router.post("/auth/login", response_model=TokenResponse)
def login(body: LoginRequest) -> TokenResponse:
    """Exchange the configured username and password for a token."""
    settings = get_settings()
    throttle = get_throttle()
    now = datetime.now(timezone.utc)

    locked_until = throttle.locked_until(now)
    if locked_until is not None:
        wait = max(1, math.ceil((locked_until - now).total_seconds()))
        raise HTTPException(
            status_code=429,
            detail="Too many failed attempts. Try again later.",
            headers={"Retry-After": str(wait)},
        )

    username_ok = hmac.compare_digest(
        body.username.encode("utf-8"), settings.username.encode("utf-8")
    )
    password_ok = verify_password(body.password, settings.password_hash)
    if not (username_ok and password_ok):
        throttle.record_failure(now)
        raise HTTPException(
            status_code=401, detail="Incorrect username or password."
        )

    throttle.record_success()
    return TokenResponse(
        access_token=create_token(
            settings.username,
            settings.token_secret,
            settings.token_minutes,
        ),
        expires_in_minutes=settings.token_minutes,
    )