"""API tests for the support and resistance endpoint."""

from datetime import date, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import main
from app.data.models import Candle
from app.data.provider import DataProviderError

START = date(2024, 1, 1)


def triangle(index: int, base: float) -> float:
    """A triangle wave from ``base`` up to ``base + 10`` and back, period 20."""
    position = index % 20
    return base + (position if position <= 10 else 20 - position)


def build_candles(bases: list[float]) -> list[Candle]:
    """One candle per base value, with a range of 1 around the close."""
    candles = []
    for index, base in enumerate(bases):
        close = triangle(index, base)
        candles.append(
            Candle(
                day=START + timedelta(days=index),
                open=close,
                high=close + 0.5,
                low=close - 0.5,
                close=close,
                volume=1000,
            )
        )
    return candles


# One band: peaks (high 100.5) on days 10, 30, 50, 70, 90 and troughs
# (low 89.5) on days 20, 40, 60, 80. The last close is 91.
WAVE = build_candles([90] * 100)

# Three bands in a row: 70-80, then 110-120, then 90-100. The last close is 91.
# Supports below it: 89.5, 80.5, 69.5. Resistances above it: 100.5, 109.5, 120.5.
STEPS = build_candles([70] * 60 + [110] * 60 + [90] * 60)


class FakeCandleService:
    """Stands in for the real service so no network or database is used."""

    def get_daily_candles(self, symbol: str, years: int):
        if symbol == "BROKEN":
            raise DataProviderError("Provider is down.")
        candles = STEPS if symbol == "STEPS" else WAVE
        return SimpleNamespace(source="fake", candles=candles)


@pytest.fixture
def client(monkeypatch) -> TestClient:
    monkeypatch.setattr(main, "candle_service", FakeCandleService())
    return TestClient(main.app)


def test_levels_returns_nearest_support_and_resistance(client):
    response = client.get("/levels/wave")

    assert response.status_code == 200
    body = response.json()
    assert body["symbol"] == "WAVE"
    assert body["source"] == "fake"
    assert body["as_of"] == "2024-04-09"
    assert body["price"] == 91.0

    assert len(body["supports"]) == 1
    assert body["supports"][0]["price"] == pytest.approx(89.5)
    assert body["supports"][0]["touches"] == 4

    assert len(body["resistances"]) == 1
    assert body["resistances"][0]["price"] == pytest.approx(100.5)
    assert body["resistances"][0]["touches"] == 5


def test_levels_default_limit_is_three_per_side_nearest_first(client):
    body = client.get("/levels/STEPS").json()

    assert body["price"] == 91.0
    assert [level["price"] for level in body["supports"]] == [89.5, 80.5, 69.5]
    assert [level["price"] for level in body["resistances"]] == [
        100.5,
        109.5,
        120.5,
    ]


def test_levels_limit_keeps_only_the_nearest_levels(client):
    body = client.get("/levels/STEPS?limit=2").json()

    assert [level["price"] for level in body["supports"]] == [89.5, 80.5]
    assert [level["price"] for level in body["resistances"]] == [100.5, 109.5]


def test_levels_rejects_invalid_limit(client):
    assert client.get("/levels/STEPS?limit=0").status_code == 422
    assert client.get("/levels/STEPS?limit=11").status_code == 422


def test_levels_reports_provider_failure_as_502(client):
    response = client.get("/levels/BROKEN")

    assert response.status_code == 502
    assert response.json()["detail"] == "Provider is down."


def test_levels_rejects_invalid_years(client):
    response = client.get("/levels/wave?years=0")

    assert response.status_code == 422