"""Tests for reading settings from environment values."""

import pytest

from app.config import ConfigError, Settings, load_settings

SECRET = "s" * 40

VALID = {
    "TRADELENS_USERNAME": "raj",
    "TRADELENS_PASSWORD_HASH": "scrypt$16384$8$1$aa$bb",
    "TRADELENS_TOKEN_SECRET": SECRET,
}


def test_all_values_are_read():
    environ = {
        **VALID,
        "TRADELENS_TOKEN_MINUTES": "30",
        "TRADELENS_MAX_FAILED_ATTEMPTS": "3",
        "TRADELENS_LOCKOUT_MINUTES": "10",
    }

    settings = load_settings(environ)

    assert settings == Settings(
        username="raj",
        password_hash="scrypt$16384$8$1$aa$bb",
        token_secret=SECRET,
        token_minutes=30,
        max_failed_attempts=3,
        lockout_minutes=10,
    )


def test_optional_values_have_defaults():
    settings = load_settings(VALID)

    assert settings.token_minutes == 60
    assert settings.max_failed_attempts == 5
    assert settings.lockout_minutes == 15


def test_every_missing_required_setting_is_named():
    with pytest.raises(ConfigError) as error:
        load_settings({"TRADELENS_USERNAME": "raj"})

    message = str(error.value)
    assert "TRADELENS_PASSWORD_HASH" in message
    assert "TRADELENS_TOKEN_SECRET" in message
    assert "TRADELENS_USERNAME" not in message


def test_a_blank_required_setting_counts_as_missing():
    with pytest.raises(ConfigError) as error:
        load_settings({**VALID, "TRADELENS_USERNAME": "   "})

    assert "TRADELENS_USERNAME" in str(error.value)


def test_a_short_token_secret_is_rejected():
    with pytest.raises(ConfigError):
        load_settings({**VALID, "TRADELENS_TOKEN_SECRET": "short"})


def test_a_number_that_is_not_whole_is_rejected():
    with pytest.raises(ConfigError):
        load_settings({**VALID, "TRADELENS_TOKEN_MINUTES": "soon"})


@pytest.mark.parametrize("value", ["0", "-5"])
def test_a_number_below_one_is_rejected(value):
    with pytest.raises(ConfigError):
        load_settings({**VALID, "TRADELENS_LOCKOUT_MINUTES": value})


def test_secrets_are_not_shown_when_settings_are_printed():
    text = repr(load_settings(VALID))

    assert SECRET not in text
    assert "scrypt$" not in text
    assert "raj" in text