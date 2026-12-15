"""Command-line tool that turns a password into a hash for the .env file.

Run: python -m app.auth.hash_cli
"""

import getpass
import sys

from app.auth.passwords import hash_password

MIN_PASSWORD_LENGTH = 8


def main() -> int:
    """Ask for a password twice and print its hash. Return an exit code."""
    password = getpass.getpass("New password: ")
    repeated = getpass.getpass("Repeat password: ")
    if password != repeated:
        print("The passwords do not match.", file=sys.stderr)
        return 1
    if len(password) < MIN_PASSWORD_LENGTH:
        print(
            f"The password must be at least {MIN_PASSWORD_LENGTH} "
            "characters long.",
            file=sys.stderr,
        )
        return 1
    print(hash_password(password))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())