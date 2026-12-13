"""Tests for the backtest trade simulation, with hand-calculated results.

Unless a test says otherwise: capital 10000, risk 1% per trade, ATR 2 with a
multiplier of 1.5 (risk per share 3), reward-to-risk 2 and no charges. A buy
at 100 therefore has a stop at 97, a target at 106 and a quantity of 33.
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


def history(*labels: str, atr: float | None = 2.0) -> list[SignalPoint]:
    return [
        SignalPoint(
            day=START + timedelta(days=index),
            close=100.0,
            label=label,
            score=0,
            atr=atr,
        )
        for index, label in enumerate(labels)
    ]


def run(candles, signals, **overrides):
    settings = {"capital": 10_000.0, "cost_rate": 0.0}
    settings.update(overrides)
    return run_backtest(candles, signals, **settings)


# Day 0 signals BUY. Day 1 opens at 100 (the entry). Day 2 reaches 107.
TARGET_CANDLES = [
    candle(0, 100, 101, 99, 100),
    candle(1, 100, 101, 99, 100.5),
    candle(2, 101, 107, 100, 106),
]


def test_a_buy_is_entered_at_the_next_open_and_exits_at_the_target():
    result = run(TARGET_CANDLES, history("BUY", "HOLD", "HOLD"))

    assert len(result.trades) == 1
    trade = result.trades[0]
    assert trade.entry_day == START + timedelta(days=1)
    assert trade.exit_day == START + timedelta(days=2)
    assert trade.entry_price == 100
    assert trade.exit_price == 106
    assert trade.quantity == 33
    assert trade.exit_reason == "target"
    assert trade.pnl == pytest.approx(198)


def test_the_equity_curve_marks_the_open_position_to_market():
    result = run(TARGET_CANDLES, history("BUY", "HOLD", "HOLD"))

    assert [point.day for point in result.equity_curve] == [
        START + timedelta(days=index) for index in range(3)
    ]
    assert [point.equity for point in result.equity_curve] == pytest.approx(
        [10_000, 10_016.5, 10_198]
    )


def test_the_stop_loss_exits_at_the_stop_price():
    candles = [candle(0, 100, 101, 99, 100), candle(1, 100, 101, 96, 98)]

    result = run(candles, history("BUY", "HOLD"))

    trade = result.trades[0]
    assert trade.exit_price == 97
    assert trade.exit_reason == "stop"
    assert trade.pnl == pytest.approx(-99)
    assert result.equity_curve[-1].equity == pytest.approx(9_901)


def test_when_stop_and_target_are_both_reached_in_one_day_the_stop_wins():
    candles = [
        candle(0, 100, 101, 99, 100),
        candle(1, 100, 101, 99, 100.5),
        candle(2, 100, 107, 96, 100),
    ]

    result = run(candles, history("BUY", "HOLD", "HOLD"))

    assert result.trades[0].exit_reason == "stop"
    assert result.trades[0].pnl == pytest.approx(-99)


def test_a_gap_below_the_stop_exits_at_the_open_not_the_stop():
    candles = [
        candle(0, 100, 101, 99, 100),
        candle(1, 100, 101, 99, 100.5),
        candle(2, 95, 96, 94, 95),
    ]

    result = run(candles, history("BUY", "HOLD", "HOLD"))

    trade = result.trades[0]
    assert trade.exit_price == 95
    assert trade.exit_reason == "stop"
    assert trade.pnl == pytest.approx(-165)


def test_an_avoid_signal_exits_at_the_next_open():
    candles = [
        candle(0, 100, 101, 99, 100),
        candle(1, 100, 101, 99, 100),
        candle(2, 102, 103, 101, 102),
    ]

    result = run(candles, history("BUY", "AVOID", "HOLD"))

    trade = result.trades[0]
    assert trade.exit_day == START + timedelta(days=2)
    assert trade.exit_price == 102
    assert trade.exit_reason == "signal"
    assert trade.pnl == pytest.approx(66)


def test_a_position_still_open_at_the_end_is_closed_at_the_last_close():
    candles = [candle(0, 100, 101, 99, 100), candle(1, 100, 101.5, 99.5, 101)]

    result = run(candles, history("BUY", "HOLD"))

    trade = result.trades[0]
    assert trade.exit_day == START + timedelta(days=1)
    assert trade.exit_price == 101
    assert trade.exit_reason == "end"
    assert trade.pnl == pytest.approx(33)


def test_without_a_buy_there_are_no_trades_and_equity_stays_flat():
    result = run(TARGET_CANDLES, history("HOLD", "AVOID", "HOLD"))

    assert result.trades == []
    assert [point.equity for point in result.equity_curve] == [10_000] * 3


def test_a_repeated_buy_does_not_add_to_the_open_position():
    result = run(TARGET_CANDLES, history("BUY", "BUY", "HOLD"))

    assert len(result.trades) == 1
    assert result.trades[0].quantity == 33
    assert result.trades[0].pnl == pytest.approx(198)


def test_charges_are_paid_on_both_sides_of_the_trade():
    result = run(TARGET_CANDLES, history("BUY", "HOLD", "HOLD"), cost_rate=0.01)

    # Buy: 33 * 100 * 1.01 = 3333. Sell: 33 * 106 * 0.99 = 3463.02.
    assert result.trades[0].pnl == pytest.approx(130.02)
    assert result.equity_curve[-1].equity == pytest.approx(10_130.02)


def test_the_quantity_is_capped_by_the_cash_available():
    result = run(
        TARGET_CANDLES,
        history("BUY", "HOLD", "HOLD"),
        capital=1_000.0,
        risk_percent=100.0,
    )

    assert result.trades[0].quantity == 10
    assert result.trades[0].pnl == pytest.approx(60)


def test_a_trade_that_cannot_afford_one_share_of_risk_is_skipped():
    result = run(TARGET_CANDLES, history("BUY", "HOLD", "HOLD"), capital=100.0)

    assert result.trades == []


def test_a_buy_without_an_atr_is_skipped():
    result = run(TARGET_CANDLES, history("BUY", "HOLD", "HOLD", atr=None))

    assert result.trades == []


def test_candles_and_history_must_have_the_same_length():
    with pytest.raises(ValueError):
        run(TARGET_CANDLES, history("BUY", "HOLD"))


def test_at_least_one_candle_is_required():
    with pytest.raises(ValueError):
        run([], [])


@pytest.mark.parametrize(
    "overrides",
    [
        {"capital": 0},
        {"risk_percent": 0},
        {"risk_percent": 101},
        {"atr_multiplier": 0},
        {"reward_to_risk": 0},
        {"cost_rate": -0.1},
    ],
)
def test_invalid_settings_are_rejected(overrides):
    with pytest.raises(ValueError):
        run(TARGET_CANDLES, history("BUY", "HOLD", "HOLD"), **overrides)