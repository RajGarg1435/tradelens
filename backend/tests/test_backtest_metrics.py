"""Tests for backtest metrics and the buy-and-hold benchmark."""

from datetime import date, timedelta
from math import sqrt

import pytest

from app.analysis.backtest import EquityPoint, Trade
from app.analysis.backtest_metrics import (
    buy_and_hold_curve,
    compute_metrics,
)
from app.data.models import Candle

START = date(2024, 1, 1)


def curve(*values: float, step_days: int = 1) -> list[EquityPoint]:
    return [
        EquityPoint(START + timedelta(days=index * step_days), value)
        for index, value in enumerate(values)
    ]


def trade(pnl: float) -> Trade:
    return Trade(
        entry_day=START,
        exit_day=START + timedelta(days=1),
        entry_price=100,
        exit_price=100,
        quantity=1,
        exit_reason="target",
        pnl=pnl,
    )


def candles(*closes: float) -> list[Candle]:
    return [
        Candle(
            day=START + timedelta(days=index),
            open=close,
            high=close,
            low=close,
            close=close,
            volume=1000,
        )
        for index, close in enumerate(closes)
    ]


def test_total_return_is_the_change_from_the_first_to_the_last_point():
    metrics = compute_metrics(curve(100, 110, 121), [])

    assert metrics.total_return == pytest.approx(0.21)


def test_annual_return_scales_the_total_return_to_one_year():
    # 1461 days is exactly four years of 365.25 days; 1.1 ** 4 = 1.4641.
    points = [
        EquityPoint(START, 100),
        EquityPoint(START + timedelta(days=1461), 146.41),
    ]

    metrics = compute_metrics(points, [])

    assert metrics.total_return == pytest.approx(0.4641)
    assert metrics.annual_return == pytest.approx(0.10)


def test_annual_return_is_zero_when_there_is_no_time_span():
    metrics = compute_metrics(curve(100), [])

    assert metrics.annual_return == 0.0
    assert metrics.total_return == 0.0


def test_max_drawdown_is_the_largest_fall_from_a_peak():
    metrics = compute_metrics(curve(100, 120, 90, 110, 80, 100), [])

    assert metrics.max_drawdown == pytest.approx(-40 / 120)


def test_max_drawdown_is_zero_when_equity_only_rises():
    metrics = compute_metrics(curve(100, 105, 110), [])

    assert metrics.max_drawdown == 0.0


def test_sharpe_ratio_uses_daily_returns_scaled_to_a_year():
    # Daily returns are +10%, -10%, +10%: mean 1/30, sample deviation
    # sqrt(0.0133333). Sharpe = mean / deviation * sqrt(252) = sqrt(21).
    metrics = compute_metrics(curve(100, 110, 99, 108.9), [])

    assert metrics.sharpe_ratio == pytest.approx(sqrt(21))


def test_sharpe_ratio_is_none_when_there_is_no_variation():
    assert compute_metrics(curve(100, 100, 100), []).sharpe_ratio is None


def test_sharpe_ratio_is_none_with_fewer_than_two_returns():
    assert compute_metrics(curve(100, 110), []).sharpe_ratio is None


def test_win_rate_counts_only_trades_with_a_profit():
    trades = [trade(10), trade(-5), trade(3), trade(0)]

    metrics = compute_metrics(curve(100, 101), trades)

    assert metrics.trades == 4
    assert metrics.win_rate == pytest.approx(0.5)


def test_win_rate_is_none_without_trades():
    metrics = compute_metrics(curve(100, 101), [])

    assert metrics.trades == 0
    assert metrics.win_rate is None


def test_metrics_need_at_least_one_equity_point():
    with pytest.raises(ValueError):
        compute_metrics([], [])


def test_buy_and_hold_follows_the_close_without_charges():
    result = buy_and_hold_curve(candles(100, 110, 121), 1000.0, cost_rate=0.0)

    assert [point.day for point in result] == [
        START + timedelta(days=index) for index in range(3)
    ]
    assert [point.equity for point in result] == pytest.approx(
        [1000, 1100, 1210]
    )


def test_buy_and_hold_pays_charges_when_buying_and_selling():
    result = buy_and_hold_curve(candles(100, 110, 121), 1000.0, cost_rate=0.01)

    shares = 1000 / (100 * 1.01)
    assert result[0].equity == pytest.approx(shares * 100)
    assert result[1].equity == pytest.approx(shares * 110)
    assert result[2].equity == pytest.approx(shares * 121 * 0.99)


def test_buy_and_hold_needs_candles_and_valid_settings():
    with pytest.raises(ValueError):
        buy_and_hold_curve([], 1000.0, cost_rate=0.0)
    with pytest.raises(ValueError):
        buy_and_hold_curve(candles(100), 0.0, cost_rate=0.0)
    with pytest.raises(ValueError):
        buy_and_hold_curve(candles(100), 1000.0, cost_rate=-0.1)