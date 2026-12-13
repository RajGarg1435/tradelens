"""Tests for the day-by-day signal history used by the backtest."""

from datetime import date, timedelta

import pytest

from app.analysis.signal_history import SignalPoint, build_signal_history
from app.data.models import Candle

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


def wave_closes(length: int) -> list[float]:
    """A triangle wave between 90 and 100 with a period of 20 candles."""
    closes = []
    for index in range(length):
        position = index % 20
        closes.append(90 + (position if position <= 10 else 20 - position))
    return closes


def test_there_is_one_point_per_candle_in_date_order():
    candles = build_candles(wave_closes(60))

    history = build_signal_history(candles)

    assert len(history) == 60
    assert [point.day for point in history] == [c.day for c in candles]
    assert [point.close for point in history] == [c.close for c in candles]
    assert all(isinstance(point, SignalPoint) for point in history)


def test_every_point_has_a_valid_label_and_a_score_in_range():
    history = build_signal_history(build_candles(wave_closes(260)))

    assert {point.label for point in history} <= {"BUY", "HOLD", "AVOID"}
    assert all(-5 <= point.score <= 5 for point in history)


def test_future_candles_never_change_an_earlier_signal():
    candles = build_candles(wave_closes(260))

    short_history = build_signal_history(candles[:150])
    long_history = build_signal_history(candles)

    assert long_history[:150] == short_history


def test_a_very_short_history_is_all_hold():
    history = build_signal_history(build_candles([100, 101, 102, 103, 104]))

    assert [point.label for point in history] == ["HOLD"] * 5


def test_at_least_one_candle_is_required():
    with pytest.raises(ValueError):
        build_signal_history([])