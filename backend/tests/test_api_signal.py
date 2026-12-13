"""API tests for the signal endpoint."""

from datetime import date, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import main
from app.data.models import Candle
from app.data.provider import DataProviderError

START = date(2024, 1, 1)


def build_candles(closes: list[float]) -> list[Candle]:
    """One doji-shaped candle per close, with a range of 1 around it."""
    return [
        Candle(
            day=START + timedelta(days=index),
            open=close,
            high=close + 0.5,
            low=close - 0.5,
            close=close,
            volume=1000,
        )
        for index, close in enumerate(closes)
    ]


# A steady rise: price above both averages, RSI at 100, no swing points.
RISING = build_candles([100 + 0.5 * index for index in range(260)])

# Too short for any indicator to have a value.
SHORT = build_candles([100, 101, 102, 103, 104])


class FakeCandleService:
    """Stands in for the real service so no network or database is used."""

    def get_daily_candles(self, symbol: str, years: int):
        if symbol == "BROKEN":
            raise DataProviderError("Provider is down.")
        candles = SHORT if symbol == "SHORT" else RISING
        return SimpleNamespace(source="fake", candles=candles)


@pytest.fixture
def client(monkeypatch) -> TestClient:
    monkeypatch.setattr(main, "candle_service", FakeCandleService())
    return TestClient(main.app)


def test_signal_lists_every_expert_with_its_vote_and_reason(client):
    response = client.get("/signal/rise")

    assert response.status_code == 200
    body = response.json()
    assert body["symbol"] == "RISE"
    assert body["source"] == "fake"
    assert body["as_of"] == "2024-09-16"
    assert body["max_score"] == 5
    assert body["label"] in {"BUY", "HOLD", "AVOID"}
    assert body["disclaimer"] == "For analysis only. Not investment advice."

    components = {item["name"]: item for item in body["components"]}
    assert list(components) == ["Trend", "RSI", "MACD", "Patterns", "Levels"]
    assert components["Trend"]["score"] == 1
    assert components["RSI"]["score"] == -1
    assert components["Patterns"]["score"] == 0
    assert components["Levels"]["score"] == 0
    assert all(item["reason"] for item in body["components"])


def test_signal_score_is_the_sum_of_the_votes(client):
    body = client.get("/signal/rise").json()

    assert body["score"] == sum(item["score"] for item in body["components"])


def test_signal_is_hold_when_there_is_too_little_history(client):
    body = client.get("/signal/SHORT").json()

    assert body["label"] == "HOLD"
    assert body["score"] == 0


def test_signal_reports_provider_failure_as_502(client):
    response = client.get("/signal/BROKEN")

    assert response.status_code == 502
    assert response.json()["detail"] == "Provider is down."


def test_signal_rejects_invalid_years(client):
    assert client.get("/signal/rise?years=0").status_code == 422