"""Tests for the temporary lock after repeated failed logins."""

from datetime import datetime, timedelta, timezone

import pytest

from app.auth.lockout import LoginThrottle

NOW = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)


def fail(throttle: LoginThrottle, times: int, at: datetime = NOW) -> None:
    for _ in range(times):
        throttle.record_failure(at)


def test_a_new_throttle_is_not_locked():
    throttle = LoginThrottle(max_attempts=3, lockout_minutes=15)

    assert throttle.locked_until(NOW) is None


def test_fewer_failures_than_the_limit_do_not_lock():
    throttle = LoginThrottle(max_attempts=3, lockout_minutes=15)

    fail(throttle, 2)

    assert throttle.locked_until(NOW) is None


def test_reaching_the_limit_locks_for_the_lockout_time():
    throttle = LoginThrottle(max_attempts=3, lockout_minutes=15)

    fail(throttle, 3)

    assert throttle.locked_until(NOW) == NOW + timedelta(minutes=15)


def test_the_lock_ends_after_the_lockout_time():
    throttle = LoginThrottle(max_attempts=3, lockout_minutes=15)
    fail(throttle, 3)

    just_before = NOW + timedelta(minutes=14, seconds=59)
    at_the_end = NOW + timedelta(minutes=15)

    assert throttle.locked_until(just_before) is not None
    assert throttle.locked_until(at_the_end) is None


def test_a_successful_login_resets_the_count():
    throttle = LoginThrottle(max_attempts=3, lockout_minutes=15)

    fail(throttle, 2)
    throttle.record_success()
    fail(throttle, 2)

    assert throttle.locked_until(NOW) is None


def test_after_a_lock_ends_the_full_number_of_attempts_is_available_again():
    throttle = LoginThrottle(max_attempts=3, lockout_minutes=15)
    fail(throttle, 3)
    later = NOW + timedelta(minutes=16)

    fail(throttle, 2, at=later)
    assert throttle.locked_until(later) is None

    fail(throttle, 1, at=later)
    assert throttle.locked_until(later) == later + timedelta(minutes=15)


@pytest.mark.parametrize("attempts, minutes", [(0, 15), (5, 0)])
def test_the_limits_must_be_positive(attempts, minutes):
    with pytest.raises(ValueError):
        LoginThrottle(max_attempts=attempts, lockout_minutes=minutes)