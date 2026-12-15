"""Application settings read from environment values.

Secrets live in a ``.env`` file in the backend folder, which is excluded from
Git, or in real environment variables. Nothing secret is written in code.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
MIN_SECRET_LENGTH = 32

REQUIRED_NAMES = (
    "TRADELENS_USERNAME",
    "TRADELENS_PASSWORD_HASH",
    "TRADELENS_TOKEN_SECRET",
)


class ConfigError(ValueError):
    """A required setting is missing or a value is not valid."""


@dataclass(frozen=True)
class Settings:
    """Login and token settings. Secret values are hidden from ``repr``."""

    username: str
    password_hash: str = field(repr=False)
    token_secret: str = field(repr=False)
    token_minutes: int = 60
    max_failed_attempts: int = 5
    lockout_minutes: int = 15


def _positive_int(environ: Mapping[str, str], name: str, default: int) -> int:
    raw = environ.get(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ConfigError(f"{name} must be a whole number.") from None
    if value < 1:
        raise ConfigError(f"{name} must be at least 1.")
    return value


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    """Build the settings, or raise ``ConfigError`` with a clear reason.

    Without an argument, the ``.env`` file is loaded first and the process
    environment is used. Tests pass a plain dictionary instead.
    """
    if environ is None:
        load_dotenv(ENV_PATH)
        environ = os.environ

    missing = [
        name for name in REQUIRED_NAMES if not environ.get(name, "").strip()
    ]
    if missing:
        raise ConfigError("Missing required settings: " + ", ".join(missing))

    secret = environ["TRADELENS_TOKEN_SECRET"].strip()
    if len(secret) < MIN_SECRET_LENGTH:
        raise ConfigError(
            f"TRADELENS_TOKEN_SECRET must be at least {MIN_SECRET_LENGTH} "
            "characters long."
        )

    return Settings(
        username=environ["TRADELENS_USERNAME"].strip(),
        password_hash=environ["TRADELENS_PASSWORD_HASH"].strip(),
        token_secret=secret,
        token_minutes=_positive_int(environ, "TRADELENS_TOKEN_MINUTES", 60),
        max_failed_attempts=_positive_int(
            environ, "TRADELENS_MAX_FAILED_ATTEMPTS", 5
        ),
        lockout_minutes=_positive_int(
            environ, "TRADELENS_LOCKOUT_MINUTES", 15
        ),
    )