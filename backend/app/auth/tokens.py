"""Signed, expiring login tokens (JWT, HS256).

The server signs a token with a secret that only it knows. A token that was
changed, signed with another secret, unsigned or past its expiry time is
never accepted.
"""

from datetime import datetime, timedelta, timezone

import jwt

ALGORITHM = "HS256"


def create_token(
    username: str,
    secret: str,
    minutes: int,
    now: datetime | None = None,
) -> str:
    """Create a token for ``username`` that expires after ``minutes``."""
    if not username:
        raise ValueError("Username must not be empty.")
    if minutes < 1:
        raise ValueError("Token lifetime must be at least 1 minute.")
    issued = now or datetime.now(timezone.utc)
    payload = {
        "sub": username,
        "iat": int(issued.timestamp()),
        "exp": int((issued + timedelta(minutes=minutes)).timestamp()),
    }
    return jwt.encode(payload, secret, algorithm=ALGORITHM)


def verify_token(
    token: str, secret: str, now: datetime | None = None
) -> str | None:
    """Return the username in a valid token, or None for any invalid token."""
    current = now or datetime.now(timezone.utc)
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[ALGORITHM],
            options={
                "require": ["sub", "iat", "exp"],
                "verify_exp": False,
                "verify_iat": False,
            },
        )
    except jwt.PyJWTError:
        return None

    expires = payload["exp"]
    if not isinstance(expires, (int, float)) or expires <= current.timestamp():
        return None
    subject = payload["sub"]
    if not isinstance(subject, str) or not subject:
        return None
    return subject