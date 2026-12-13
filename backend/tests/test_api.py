"""Tests for the HTTP API, using a fake candle service instead of the network."""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app import main
from app.data.manager import CandleResult
from app.data.models import Candle
from app.data.provider import DataProviderError

START = date(2024, 3, 1)


def make_candles(specs: list[tuple[float, float, float, float]]) -> list[Candle]:
    """Build one candle per day from (open, high, low, close) tuples."""
    return [
        Candle(
            day=START + timedelta(days=index),
            open=open_,
            high=high,
            low=low,
            close=close,
            volume=1000,
        )
        for index, (open_, high, low, close) in enumerate(specs)
    ]


def trend_candles(count: int = 60) -> list[Candle]:
    """Green candles closing 100, 101, 102 and so on, with a true range of 1.5."""
    return make_candles(
        [
            (100 + i - 0.5, 100 + i + 0.5, 100 + i - 1.0, 100 + i)
            for i in range(count)
        ]
    )


def hammer_candles() -> list[Candle]:
    """Six small red candles in a downtrend, then a hammer."""
    downtrend = [
        (close + 1, close + 1.3, close - 0.3, close)
        for close in (110, 108, 106, 104, 102, 100)
    ]
    return make_candles(downtrend + [(99.5, 100.1, 96, 100)])


class FakeCandleService:
    """Returns prepared candles by symbol and fails for the symbol BROKEN."""

    def __init__(self) -> None:
        self.series = {
            "TREND": trend_candles(),
            "HAMMER": hammer_candles(),
            "DOJI": make_candles([(100, 102, 98, 100.1)]),
            "BADTICK": make_candles([(100, 120, 80, 100.5)]),
        }

    def get_daily_candles(self, symbol: str, years: int) -> CandleResult:
        key = symbol.strip().upper()
        if key == "BROKEN":
            raise DataProviderError("boom: provider unavailable")
        if key not in self.series:
            raise DataProviderError(f"no data for {key}")
        return CandleResult(candles=self.series[key], source="fake")


@pytest.fixture
def client(monkeypatch) -> TestClient:
    monkeypatch.setattr(main, "candle_service", FakeCandleService())
    return TestClient(main.app)


def test_health_reports_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_search_puts_the_exact_symbol_first(client):
    response = client.get("/search", params={"q": "GOLDBEES"})

    assert response.status_code == 200
    assert response.json()[0]["symbol"] == "GOLDBEES"


def test_search_respects_the_limit(client):
    response = client.get("/search", params={"q": "tata", "limit": 3})

    assert response.status_code == 200
    assert len(response.json()) == 3


def test_search_requires_a_query(client):
    assert client.get("/search").status_code == 422
    assert client.get("/search", params={"q": ""}).status_code == 422


def test_candles_returns_candles_with_source_and_no_warnings(client):
    response = client.get("/candles/TREND", params={"years": 1})
    body = response.json()

    assert response.status_code == 200
    assert body["symbol"] == "TREND"
    assert body["source"] == "fake"
    assert body["count"] == 60
    assert len(body["candles"]) == 60
    assert body["warnings"] == []


def test_candles_symbol_is_normalised_to_upper_case(client):
    response = client.get("/candles/trend")

    assert response.status_code == 200
    assert response.json()["symbol"] == "TREND"


def test_candles_provider_failure_returns_502(client):
    response = client.get("/candles/BROKEN")

    assert response.status_code == 502
    assert "boom" in response.json()["detail"]


@pytest.mark.parametrize("years", [0, 11])
def test_candles_rejects_years_out_of_range(client, years):
    response = client.get("/candles/TREND", params={"years": years})

    assert response.status_code == 422


def test_indicators_are_null_until_enough_history_exists(client):
    response = client.get("/indicators/TREND")
    body = response.json()
    rows = body["rows"]

    assert response.status_code == 200
    assert body["count"] == 60
    assert rows[48]["sma_50"] is None
    assert rows[49]["sma_50"] is not None
    assert all(row["sma_200"] is None for row in rows)
    assert rows[12]["atr_14"] is None
    assert rows[13]["atr_14"] == pytest.approx(1.5)
    assert rows[14]["rsi_14"] == 100.0
    assert rows[-1]["close"] == 159.0


def test_indicators_provider_failure_returns_502(client):
    assert client.get("/indicators/BROKEN").status_code == 502


def test_patterns_report_a_hammer_after_a_downtrend(client):
    response = client.get("/patterns/HAMMER")
    body = response.json()

    assert response.status_code == 200
    assert body["as_of"] == "2024-03-07"
    assert body["count"] == 1
    assert body["matches"] == [
        {
            "day": "2024-03-07",
            "pattern": "hammer",
            "bias": "bullish",
            "trend": "down",
        }
    ]


def test_patterns_report_a_doji(client):
    response = client.get("/patterns/DOJI")

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert response.json()["matches"][0]["pattern"] == "doji"


def test_patterns_skip_days_flagged_as_bad_ticks(client):
    response = client.get("/patterns/BADTICK")

    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_patterns_provider_failure_returns_502(client):
    assert client.get("/patterns/BROKEN").status_code == 502


def test_risk_plan_matches_hand_calculation(client):
    response = client.get("/risk/TREND", params={"capital": 100000})
    body = response.json()
    plan = body["plan"]

    assert response.status_code == 200
    assert body["as_of"] == "2024-04-29"
    assert body["atr_period"] == 14
    assert plan["entry"] == pytest.approx(159.0)
    assert plan["atr"] == pytest.approx(1.5)
    assert plan["stop_loss"] == pytest.approx(156.75)
    assert plan["risk_per_unit"] == pytest.approx(2.25)
    assert plan["risk_amount"] == pytest.approx(1000.0)
    assert plan["quantity"] == 444
    assert plan["target"] == pytest.approx(163.5)
    assert plan["capital_required"] == pytest.approx(70596.0)
    assert plan["exceeds_capital"] is False


def test_risk_rejects_an_unsupported_atr_multiplier(client):
    response = client.get(
        "/risk/TREND", params={"capital": 100000, "atr_multiplier": 1.3}
    )

    assert response.status_code == 422


@pytest.mark.parametrize("params", [{"capital": 0}, {}])
def test_risk_requires_a_positive_capital(client, params):
    response = client.get("/risk/TREND", params=params)

    assert response.status_code == 422


def test_risk_needs_enough_history_for_atr(client):
    response = client.get("/risk/HAMMER", params={"capital": 100000})

    assert response.status_code == 422
    assert "ATR" in response.json()["detail"]


def test_risk_provider_failure_returns_502(client):
    response = client.get("/risk/BROKEN", params={"capital": 100000})

    assert response.status_code == 502