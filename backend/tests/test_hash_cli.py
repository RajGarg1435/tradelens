"""Tests for the password hash command-line tool."""

import pytest

from app.auth import hash_cli
from app.auth.passwords import verify_password


def answer_with(monkeypatch, *answers: str) -> None:
    replies = iter(answers)
    monkeypatch.setattr(
        hash_cli.getpass, "getpass", lambda prompt="": next(replies)
    )


def test_it_prints_a_hash_that_verifies_the_password(monkeypatch, capsys):
    answer_with(monkeypatch, "long-enough-pw", "long-enough-pw")

    exit_code = hash_cli.main()

    printed = capsys.readouterr().out.strip()
    assert exit_code == 0
    assert verify_password("long-enough-pw", printed) is True


def test_passwords_that_do_not_match_print_no_hash(monkeypatch, capsys):
    answer_with(monkeypatch, "long-enough-pw", "another-password")

    exit_code = hash_cli.main()

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.out == ""
    assert "do not match" in captured.err


def test_a_short_password_is_rejected(monkeypatch, capsys):
    answer_with(monkeypatch, "short", "short")

    exit_code = hash_cli.main()

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.out == ""
    assert "at least" in captured.err