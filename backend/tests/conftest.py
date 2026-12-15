"""Shared test setup."""

import pytest

from app import main
from app.auth.routes import require_user


@pytest.fixture(autouse=True)
def skip_login_for_api_tests():
    """Let API tests call protected endpoints without a login token.

    Tests that check the login itself remove this override first.
    """
    main.app.dependency_overrides[require_user] = lambda: "test-user"
    yield
    main.app.dependency_overrides.pop(require_user, None)