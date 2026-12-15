"""Tests for creating and verifying login tokens."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.auth.tokens import create_token, verify_token

SECRET = "t" * 40
NOW = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)


def test_a_fresh_token_gives_back_the_username():
    token = create_token("raj", SECRET, minutes=60, now=NOW)

    assert verify_token(token, SECRET, now=NOW) == "raj"


def test_a_token_is_valid_until_just_before_it_expires():
    token = create_token("raj", SECRET, minutes=60, now=NOW)

    later = NOW + timedelta(minutes=59, seconds=59)

    assert verify_token(token, SECRET, now=later) == "raj"


def test_an_expired_token_is_rejected():
    token = create_token("raj", SECRET, minutes=60, now=NOW)

    later = NOW + timedelta(minutes=60)

    assert verify_token(token, SECRET, now=later) is None


def test_a_token_signed_with_another_secret_is_rejected():
    token = create_token("raj", "x" * 40, minutes=60, now=NOW)

    assert verify_token(token, SECRET, now=NOW) is None


def test_a_token_with_a_changed_payload_is_rejected():
    genuine = create_token("raj", SECRET, minutes=60, now=NOW)
    attacker = create_token("attacker", SECRET, minutes=60, now=NOW)
    header, _, signature = genuine.split(".")
    _, forged_payload, _ = attacker.split(".")

    forged = f"{header}.{forged_payload}.{signature}"

    assert verify_token(forged, SECRET, now=NOW) is None


def test_garbage_is_rejected():
    assert verify_token("not-a-token", SECRET, now=NOW) is None
    assert verify_token("", SECRET, now=NOW) is None


def test_a_token_without_a_signature_is_rejected():
    payload = {
        "sub": "raj",
        "iat": int(NOW.timestamp()),
        "exp": int((NOW + timedelta(minutes=60)).timestamp()),
    }
    unsigned = jwt.encode(payload, "", algorithm="none")

    assert verify_token(unsigned, SECRET, now=NOW) is None


def test_a_token_without_an_expiry_is_rejected():
    token = jwt.encode(
        {"sub": "raj", "iat": int(NOW.timestamp())},
        SECRET,
        algorithm="HS256",
    )

    assert verify_token(token, SECRET, now=NOW) is None


def test_a_token_needs_a_username():
    with pytest.raises(ValueError):
        create_token("", SECRET, minutes=60, now=NOW)


def test_a_token_needs_a_positive_lifetime():
    with pytest.raises(ValueError):
        create_token("raj", SECRET, minutes=0, now=NOW)