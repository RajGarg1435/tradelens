"""Password hashing with scrypt from the Python standard library.

A password is never stored. Only a salted, deliberately slow hash is kept, in
the form ``scrypt$n$r$p$salt_hex$hash_hex``.
"""

import hashlib
import hmac
import secrets

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
KEY_LENGTH = 32
SALT_LENGTH = 16
PREFIX = "scrypt"


def hash_password(password: str, salt: bytes | None = None) -> str:
    """Return a salted scrypt hash of the password.

    ``salt`` is random unless a fixed value is passed, which only tests do.
    """
    if not password:
        raise ValueError("Password must not be empty.")
    if salt is None:
        salt = secrets.token_bytes(SALT_LENGTH)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=KEY_LENGTH,
    )
    return (
        f"{PREFIX}${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}"
        f"${salt.hex()}${digest.hex()}"
    )


def verify_password(password: str, stored: str) -> bool:
    """Check a password against a stored hash. A bad stored value gives False."""
    parts = stored.split("$")
    if len(parts) != 6 or parts[0] != PREFIX:
        return False
    try:
        n, r, p = int(parts[1]), int(parts[2]), int(parts[3])
        salt = bytes.fromhex(parts[4])
        expected = bytes.fromhex(parts[5])
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=n,
            r=r,
            p=p,
            dklen=len(expected),
        )
    except ValueError:
        return False
    return hmac.compare_digest(actual, expected)