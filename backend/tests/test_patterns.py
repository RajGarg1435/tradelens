"""Tests for candlestick pattern detection."""

from datetime import date

import pytest

from app.analysis.patterns import is_doji
from app.data.models import Candle


def make_candle(open_: float, high: float, low: float, close: float) -> Candle:
    return Candle(
        day=date(2026, 1, 5),
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=1000,
    )


def test_small_body_with_long_wicks_is_a_doji():
    candle = make_candle(open_=100, high=102, low=98, close=100.2)

    assert is_doji(candle) is True


def test_large_body_is_not_a_doji():
    candle = make_candle(open_=100, high=104, low=99, close=103)

    assert is_doji(candle) is False


def test_doji_works_for_a_falling_candle_too():
    candle = make_candle(open_=100.2, high=102, low=98, close=100)

    assert is_doji(candle) is True


def test_candle_with_no_range_is_not_a_doji():
    candle = make_candle(open_=100, high=100, low=100, close=100)

    assert is_doji(candle) is False


def test_body_ratio_threshold_can_be_changed():
    candle = make_candle(open_=100, high=102, low=98, close=102)  # body 2 of 4

    assert is_doji(candle, max_body_ratio=0.5) is True
    assert is_doji(candle, max_body_ratio=0.4) is False


def test_invalid_body_ratio_is_rejected():
    candle = make_candle(open_=100, high=102, low=98, close=100)

    with pytest.raises(ValueError):
        is_doji(candle, max_body_ratio=0)
    with pytest.raises(ValueError):
        is_doji(candle, max_body_ratio=1.5)