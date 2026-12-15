"""Tests for the login endpoint and token protection, on a small test app."""

from datetime import datetime, timezone

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.auth import routes
from app.auth.lockout import LoginThrottle
from app.auth.passwords import hash_password
from app.auth.routes import auth_router, require_user
from app.auth.tokens import create_token
from app.config import Settings

SECRET = "t" * 40
PASSWORD = "correct-password"
SETTINGS = Settings(
    username="raj",
    password_hash=hash_password(PASSWORD),
    token_secret=SECRET,
    token_minutes=60,
    max_failed_attempts=3,
    lockout_minutes=15,
)


def build_app() -> FastAPI:
    app = FastAPI(dependencies=[Depends(require_user)])
    app.include_router(auth_router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/secret")
    def secret() -> dict[str, int]:
        return {"data": 1}

    return app


@pytest.fixture
def client(monkeypatch) -> TestClient:
    throttle = LoginThrottle(max_attempts=3, lockout_minutes=15)
    monkeypatch.setattr(routes, "get_settings", lambda: SETTINGS)
    monkeypatch.setattr(routes, "get_throttle", lambda: throttle)
    return TestClient(build_app())


def login(client: TestClient, username: str = "raj", password: str = PASSWORD):
    return client.post(
        "/auth/login", json={"username": username, "password": password}
    )


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_a_correct_login_returns_a_token_that_opens_protected_endpoints(client):
    response = login(client)

    assert response.status_code == 200
    token = response.json()["access_token"]
    assert client.get("/secret", headers=bearer(token)).status_code == 200


def test_the_login_response_describes_the_token(client):
    body = login(client).json()

    assert body["token_type"] == "bearer"
    assert body["expires_in_minutes"] == 60


def test_a_wrong_password_is_rejected(client):
    response = login(client, password="wrong-password")

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect username or password."
    assert "access_token" not in response.json()


def test_a_wrong_username_gives_the_same_message(client):
    response = login(client, username="someone-else")

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect username or password."


def test_a_protected_endpoint_needs_a_token(client):
    response = client.get("/secret")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_a_garbage_token_is_rejected(client):
    response = client.get("/secret", headers=bearer("not-a-token"))

    assert response.status_code == 401


def test_a_token_signed_with_another_secret_is_rejected(client):
    token = create_token("raj", "x" * 40, minutes=60)

    assert client.get("/secret", headers=bearer(token)).status_code == 401


def test_an_expired_token_is_rejected(client):
    long_ago = datetime(2020, 1, 1, tzinfo=timezone.utc)
    token = create_token("raj", SECRET, minutes=60, now=long_ago)

    assert client.get("/secret", headers=bearer(token)).status_code == 401


def test_a_token_for_another_username_is_rejected(client):
    token = create_token("someone-else", SECRET, minutes=60)

    assert client.get("/secret", headers=bearer(token)).status_code == 401


def test_the_health_check_needs_no_token(client):
    assert client.get("/health").status_code == 200


def test_the_api_documentation_needs_no_token(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_repeated_failures_lock_the_login_even_for_the_right_password(client):
    for _ in range(3):
        assert login(client, password="wrong-password").status_code == 401

    response = login(client)

    assert response.status_code == 429
    assert int(response.headers["retry-after"]) >= 1


def test_a_correct_login_resets_the_failure_count(client):
    login(client, password="wrong-password")
    login(client, password="wrong-password")
    assert login(client).status_code == 200

    login(client, password="wrong-password")
    login(client, password="wrong-password")

    assert login(client).status_code == 200


def test_a_login_with_missing_fields_is_a_validation_error(client):
    response = client.post("/auth/login", json={"username": "raj"})

    assert response.status_code == 422