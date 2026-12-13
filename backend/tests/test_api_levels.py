"""API tests for the support and resistance endpoint."""

from datetime import date, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import main
from app.data.models import Candle
from app.data.provider import DataProviderError

START = date(2024, 1, 1)


def wave_candles() -> list[Candle]:
    """100 candles on a triangle wave between 90 and 100, period 20.

    Peaks (high 100.5) fall on days 10, 30, 50, 70 and 90. Troughs (low 89.5)
    fall on days 20, 40, 60 and 80. The last close is 91.
    """
    candles = []
    for index in range(100):
        position = index % 20
        close = 90 + position if position <= 10 else 90 + (20 - position)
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


class FakeCandleService:
    """Stands in for the real service so no network or database is used."""

    def get_daily_candles(self, symbol: str, years: int):
        if symbol == "BROKEN":
            raise DataProviderError("Provider is down.")
        return SimpleNamespace(source="fake", candles=wave_candles())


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


def test_levels_reports_provider_failure_as_502(client):
    response = client.get("/levels/BROKEN")

    assert response.status_code == 502
    assert response.json()["detail"] == "Provider is down."


def test_levels_rejects_invalid_years(client):
    response = client.get("/levels/wave?years=0")

    assert response.status_code == 422