"""API tests for GET /ml/{symbol} with a fake candle service."""

import math
from datetime import date, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import main
from app.data.models import Candle
from app.data.provider import DataProviderError

START = date(2024, 1, 1)


def wavy_candles(length: int) -> list[Candle]:
    candles = []
    for index in range(length):
        close = round(100 + 0.3 * index + 5 * math.sin(index / 7), 2)
        candles.append(
            Candle(
                day=START + timedelta(days=index),
                open=close,
                high=close + 1,
                low=close - 1,
                close=close,
                volume=1000 + 10 * (index % 7),
            )
        )
    return candles


class FakeCandleService:
    def __init__(self, candles: list[Candle]) -> None:
        self.candles = candles
        self.calls: list[tuple[str, int]] = []

    def get_daily_candles(self, symbol: str, years: int):
        self.calls.append((symbol, years))
        return SimpleNamespace(source="fake", candles=self.candles)


class FailingCandleService:
    def get_daily_candles(self, symbol: str, years: int):
        raise DataProviderError("Provider unavailable.")


@pytest.fixture
def client() -> TestClient:
    return TestClient(main.app)


def test_ml_returns_the_probability_and_the_track_record(client, monkeypatch):
    candles = wavy_candles(700)
    monkeypatch.setattr(main, "candle_service", FakeCandleService(candles))

    response = client.get("/ml/goldbees")

    assert response.status_code == 200
    body = response.json()
    assert body["symbol"] == "GOLDBEES"
    assert body["source"] == "fake"
    assert body["as_of"] == candles[-1].day.isoformat()
    assert body["horizon_days"] == 5
    assert 0.0 <= body["probability_up"] <= 1.0
    assert 0.0 <= body["test_accuracy"] <= 1.0
    assert 0.5 <= body["majority_accuracy"] <= 1.0
    assert isinstance(body["beats_baseline"], bool)
    assert body["train_rows"] > 0
    assert body["test_rows"] > 0
    assert "guarantee" in body["disclaimer"].lower()


def test_ml_defaults_to_logistic_and_five_years(client, monkeypatch):
    service = FakeCandleService(wavy_candles(700))
    monkeypatch.setattr(main, "candle_service", service)

    body = client.get("/ml/GOLDBEES").json()

    assert body["model"] == "logistic"
    assert service.calls == [("GOLDBEES", 5)]


def test_ml_accepts_the_xgboost_model(client, monkeypatch):
    monkeypatch.setattr(
        main, "candle_service", FakeCandleService(wavy_candles(700))
    )

    response = client.get("/ml/GOLDBEES?model=xgboost")

    assert response.status_code == 200
    assert response.json()["model"] == "xgboost"


def test_ml_rejects_an_unknown_model(client, monkeypatch):
    monkeypatch.setattr(
        main, "candle_service", FakeCandleService(wavy_candles(700))
    )

    response = client.get("/ml/GOLDBEES?model=random_forest")

    assert response.status_code == 422


def test_ml_rejects_a_history_that_is_too_short(client, monkeypatch):
    monkeypatch.setattr(
        main, "candle_service", FakeCandleService(wavy_candles(100))
    )

    response = client.get("/ml/GOLDBEES")

    assert response.status_code == 422


def test_ml_reports_a_data_provider_failure_as_502(client, monkeypatch):
    monkeypatch.setattr(main, "candle_service", FailingCandleService())

    response = client.get("/ml/GOLDBEES")

    assert response.status_code == 502
    assert response.json()["detail"] == "Provider unavailable."


@pytest.mark.parametrize("years", [0, 11])
def test_ml_validates_the_years_range(client, monkeypatch, years):
    monkeypatch.setattr(
        main, "candle_service", FakeCandleService(wavy_candles(700))
    )

    response = client.get(f"/ml/GOLDBEES?years={years}")

    assert response.status_code == 422