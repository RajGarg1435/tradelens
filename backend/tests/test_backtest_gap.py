"""Tests for the rule that skips entries after a large gap up.

Settings: capital 10000, risk 1%, ATR 2 and signal-day close 100, so a gap
limit of 1 ATR means an entry is skipped when the next open is above 102.
"""

from datetime import date, timedelta

import pytest

from app.analysis.backtest import run_backtest
from app.analysis.signal_history import SignalPoint
from app.data.models import Candle

START = date(2024, 1, 1)


def candle(
    index: int, open_: float, high: float, low: float, close: float
) -> Candle:
    return Candle(
        day=START + timedelta(days=index),
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=1000,
    )


def history(*labels: str) -> list[SignalPoint]:
    return [
        SignalPoint(
            day=START + timedelta(days=index),
            close=100.0,
            label=label,
            score=0,
            atr=2.0,
        )
        for index, label in enumerate(labels)
    ]


def run(candles, signals, **overrides):
    settings = {"capital": 10_000.0, "cost_rate": 0.0}
    settings.update(overrides)
    return run_backtest(candles, signals, **settings)


def test_a_gap_up_above_the_limit_skips_the_entry():
    candles = [candle(0, 100, 101, 99, 100), candle(1, 103, 104, 102, 103.5)]

    result = run(candles, history("BUY", "HOLD"))

    assert result.trades == []
    assert [point.equity for point in result.equity_curve] == [10_000, 10_000]


def test_a_gap_up_exactly_at_the_limit_still_enters():
    candles = [candle(0, 100, 101, 99, 100), candle(1, 102, 103, 101, 102.5)]

    result = run(candles, history("BUY", "HOLD"))

    trade = result.trades[0]
    assert trade.entry_price == 102
    assert trade.exit_reason == "end"
    assert trade.pnl == pytest.approx(16.5)


def test_a_gap_down_still_enters_at_the_lower_price():
    candles = [candle(0, 100, 101, 99, 100), candle(1, 98, 99, 97.5, 98.5)]

    result = run(candles, history("BUY", "HOLD"))

    trade = result.trades[0]
    assert trade.entry_price == 98
    assert trade.pnl == pytest.approx(16.5)


def test_a_larger_gap_limit_allows_the_entry():
    candles = [candle(0, 100, 101, 99, 100), candle(1, 103, 104, 102, 103.5)]

    result = run(candles, history("BUY", "HOLD"), max_gap_atr=2.0)

    assert result.trades[0].entry_price == 103
    assert result.trades[0].pnl == pytest.approx(16.5)


def test_the_gap_limit_cannot_be_negative():
    candles = [candle(0, 100, 101, 99, 100), candle(1, 100, 101, 99, 100)]

    with pytest.raises(ValueError):
        run(candles, history("BUY", "HOLD"), max_gap_atr=-1)