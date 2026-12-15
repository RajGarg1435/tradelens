"""Tests that the real application is protected by the login token."""

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app import main
from app.auth import routes
from app.auth.lockout import LoginThrottle
from app.auth.passwords import hash_password
from app.auth.routes import require_user
from app.config import Settings

PASSWORD = "correct-password"
SETTINGS = Settings(
    username="raj",
    password_hash=hash_password(PASSWORD),
    token_secret="t" * 40,
    token_minutes=60,
    max_failed_attempts=3,
    lockout_minutes=15,
)

PROTECTED_PATHS = [
    "/search?q=gold",
    "/candles/GOLDBEES",
    "/indicators/GOLDBEES",
    "/patterns/GOLDBEES",
    "/levels/GOLDBEES",
    "/signal/GOLDBEES",
    "/ml/GOLDBEES",
    "/backtest/GOLDBEES",
    "/risk/GOLDBEES?capital=1000",
]


@pytest.fixture
def client(monkeypatch) -> TestClient:
    main.app.dependency_overrides.pop(require_user, None)
    throttle = LoginThrottle(max_attempts=3, lockout_minutes=15)
    monkeypatch.setattr(routes, "get_settings", lambda: SETTINGS)
    monkeypatch.setattr(routes, "get_throttle", lambda: throttle)
    return TestClient(main.app)


def test_every_endpoint_of_the_application_is_guarded():
    api_routes = [
        route for route in main.app.routes if isinstance(route, APIRoute)
    ]

    assert len(api_routes) >= 10
    for route in api_routes:
        guards = [dep.call for dep in route.dependant.dependencies]
        assert require_user in guards, f"{route.path} is not guarded"


@pytest.mark.parametrize("path", PROTECTED_PATHS)
def test_data_endpoints_refuse_requests_without_a_token(client, path):
    assert client.get(path).status_code == 401


def test_the_health_check_stays_public(client):
    assert client.get("/health").status_code == 200


def test_a_login_token_opens_the_real_application(client):
    login = client.post(
        "/auth/login", json={"username": "raj", "password": PASSWORD}
    )
    token = login.json()["access_token"]

    response = client.get(
        "/search?q=gold", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)