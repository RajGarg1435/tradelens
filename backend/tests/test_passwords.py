"""Tests for password hashing and verification."""

import hashlib

import pytest

from app.auth.passwords import hash_password, verify_password


def test_a_correct_password_is_accepted():
    stored = hash_password("correct horse")

    assert verify_password("correct horse", stored) is True


def test_a_wrong_password_is_rejected():
    stored = hash_password("correct horse")

    assert verify_password("wrong horse", stored) is False


def test_the_stored_value_does_not_contain_the_password():
    stored = hash_password("correct horse")

    assert stored.startswith("scrypt$")
    assert "correct horse" not in stored


def test_the_same_password_gives_a_different_hash_each_time():
    assert hash_password("correct horse") != hash_password("correct horse")


def test_the_hash_matches_an_independent_scrypt_calculation():
    salt = bytes(range(16))

    stored = hash_password("correct horse", salt=salt)

    expected = hashlib.scrypt(
        b"correct horse", salt=salt, n=2**14, r=8, p=1, dklen=32
    )
    assert stored == f"scrypt$16384$8$1${salt.hex()}${expected.hex()}"


def test_unicode_passwords_work():
    stored = hash_password("pässwörd-₹")

    assert verify_password("pässwörd-₹", stored) is True
    assert verify_password("passwoerd-rs", stored) is False


def test_an_empty_password_cannot_be_hashed():
    with pytest.raises(ValueError):
        hash_password("")


@pytest.mark.parametrize(
    "stored",
    [
        "",
        "plain-text-password",
        "scrypt$16384$8",
        "bcrypt$16384$8$1$aa$bb",
        "scrypt$x$8$1$aa$bb",
        "scrypt$16384$8$1$not-hex$not-hex",
    ],
)
def test_a_malformed_stored_value_never_verifies(stored):
    assert verify_password("correct horse", stored) is False