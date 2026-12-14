"""API tests for the backtest endpoint."""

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


# A steady rise from 100 to 229.5 over 260 days.
RISING = build_candles([100 + 0.5 * index for index in range(260)])

# Too short for any signal other than HOLD.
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


def test_backtest_returns_metrics_trades_and_both_curves(client):
    response = client.get("/backtest/rise?capital=10000&cost_rate=0")

    assert response.status_code == 200
    body = response.json()
    assert body["symbol"] == "RISE"
    assert body["source"] == "fake"
    assert body["period_start"] == "2024-01-01"
    assert body["period_end"] == "2024-09-16"
    assert body["capital"] == 10000
    assert "does not guarantee" in body["disclaimer"]

    assert len(body["strategy_curve"]) == 260
    assert len(body["buy_and_hold_curve"]) == 260
    assert body["strategy_curve"][0]["equity"] == 10000

    assert body["strategy"]["trades"] == len(body["trades"])
    for trade in body["trades"]:
        assert trade["quantity"] >= 1
        assert trade["exit_day"] >= trade["entry_day"]
        assert trade["exit_reason"] in {"stop", "target", "signal", "end"}


def test_buy_and_hold_follows_the_price_without_charges(client):
    body = client.get("/backtest/rise?capital=10000&cost_rate=0").json()

    # 100 -> 229.5 is a 2.295 times rise, so 10000 becomes 22950.
    assert body["buy_and_hold_curve"][0]["equity"] == 10000
    assert body["buy_and_hold_curve"][-1]["equity"] == pytest.approx(22950)
    assert body["buy_and_hold"]["total_return"] == pytest.approx(1.295)
    assert body["buy_and_hold"]["trades"] == 0
    assert body["buy_and_hold"]["win_rate"] is None


def test_a_history_too_short_for_signals_makes_no_trades(client):
    body = client.get("/backtest/SHORT?capital=10000").json()

    assert body["trades"] == []
    assert body["strategy"]["trades"] == 0
    assert body["strategy"]["win_rate"] is None
    assert body["strategy"]["total_return"] == 0
    assert [point["equity"] for point in body["strategy_curve"]] == [10000] * 5


def test_backtest_reports_provider_failure_as_502(client):
    response = client.get("/backtest/BROKEN")

    assert response.status_code == 502
    assert response.json()["detail"] == "Provider is down."


@pytest.mark.parametrize(
    "query",
    [
        "years=0",
        "capital=0",
        "atr_multiplier=1.3",
        "cost_rate=-0.1",
        "cost_rate=0.5",
    ],
)
def test_backtest_rejects_invalid_settings(client, query):
    response = client.get(f"/backtest/rise?{query}")

    assert response.status_code == 422