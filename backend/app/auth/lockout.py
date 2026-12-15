"""A temporary lock after repeated failed logins.

The state is kept in memory, so it is cleared when the server restarts. The
application has a single user, so one counter covers every login attempt.
"""

from datetime import datetime, timedelta


class LoginThrottle:
    """Counts failed logins and locks login for a while after too many."""

    def __init__(self, max_attempts: int, lockout_minutes: int) -> None:
        if max_attempts < 1:
            raise ValueError("Maximum attempts must be at least 1.")
        if lockout_minutes < 1:
            raise ValueError("Lockout time must be at least 1 minute.")
        self._max_attempts = max_attempts
        self._lockout = timedelta(minutes=lockout_minutes)
        self._failures = 0
        self._locked_until: datetime | None = None

    def locked_until(self, now: datetime) -> datetime | None:
        """The time the lock ends, or None when login is allowed."""
        if self._locked_until is not None and now >= self._locked_until:
            self._locked_until = None
        return self._locked_until

    def record_failure(self, now: datetime) -> None:
        """Count one failed login and lock when the limit is reached."""
        self._failures += 1
        if self._failures >= self._max_attempts:
            self._locked_until = now + self._lockout
            self._failures = 0

    def record_success(self) -> None:
        """Forget earlier failures after a correct login."""
        self._failures = 0