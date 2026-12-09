"""Tests for YFinanceProvider using a fake yfinance response."""

import pandas as pd
import pytest

from app.data import yfinance_provider
from app.data.provider import DataProviderError
from app.data.yfinance_provider import YFinanceProvider


class FakeTicker:
    """Stands in for yfinance.Ticker and returns a prepared table."""

    frame = pd.DataFrame()
    requested: list[str] = []

    def __init__(self, ticker: str) -> None:
        FakeTicker.requested.append(ticker)

    def history(self, **kwargs) -> pd.DataFrame:
        return FakeTicker.frame


def make_frame(rows: list[tuple]) -> pd.DataFrame:
    """Build a table shaped like yfinance output: (date, o, h, l, c, volume)."""
    index = pd.to_datetime([row[0] for row in rows])
    data = {
        "Open": [row[1] for row in rows],
        "High": [row[2] for row in rows],
        "Low": [row[3] for row in rows],
        "Close": [row[4] for row in rows],
        "Volume": [row[5] for row in rows],
    }
    return pd.DataFrame(data, index=index)


@pytest.fixture(autouse=True)
def fake_yfinance(monkeypatch):
    FakeTicker.requested = []
    monkeypatch.setattr(yfinance_provider.yf, "Ticker", FakeTicker)


def test_rows_become_rounded_candles():
    FakeTicker.frame = make_frame(
        [("2026-12-01", 82.0000123, 83.004, 81.5, 82.4049, 150000)]
    )

    candles = YFinanceProvider().get_daily_candles("goldbees")

    assert len(candles) == 1
    assert candles[0].high == 83.0
    assert candles[0].close == 82.4
    assert FakeTicker.requested == ["GOLDBEES.NS"]


def test_zero_volume_rows_are_skipped():
    FakeTicker.frame = make_frame(
        [
            ("2026-12-01", 82.0, 83.0, 81.5, 82.4, 150000),
            ("2026-12-02", 82.4, 82.4, 82.4, 82.4, 0),
        ]
    )

    candles = YFinanceProvider().get_daily_candles("GOLDBEES")

    assert len(candles) == 1


def test_rows_with_missing_prices_are_skipped():
    FakeTicker.frame = make_frame(
        [
            ("2026-12-01", 82.0, 83.0, 81.5, 82.4, 150000),
            ("2026-12-02", float("nan"), 83.0, 81.5, 82.4, 150000),
        ]
    )

    candles = YFinanceProvider().get_daily_candles("GOLDBEES")

    assert len(candles) == 1


def test_empty_response_raises_provider_error():
    FakeTicker.frame = pd.DataFrame()

    with pytest.raises(DataProviderError):
        YFinanceProvider().get_daily_candles("NOTAREALSTOCK")


def test_error_when_every_row_is_invalid():
    FakeTicker.frame = make_frame([("2026-12-01", 82.4, 82.4, 82.4, 82.4, 0)])

    with pytest.raises(DataProviderError):
        YFinanceProvider().get_daily_candles("GOLDBEES")