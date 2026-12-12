"""Tests for hammer candle detection."""

from datetime import date

import pytest

from app.analysis.patterns import is_hammer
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


def test_small_body_at_top_with_long_lower_wick_is_a_hammer():
    candle = make_candle(open_=99.5, high=100.1, low=96, close=100)

    assert is_hammer(candle) is True


def test_hammer_can_have_a_falling_body():
    candle = make_candle(open_=100, high=100.1, low=96, close=99.5)

    assert is_hammer(candle) is True


def test_long_upper_wick_is_not_a_hammer():
    candle = make_candle(open_=99.5, high=104, low=99.4, close=100)

    assert is_hammer(candle) is False


def test_short_lower_wick_is_not_a_hammer():
    candle = make_candle(open_=99, high=101, low=98.5, close=100)

    assert is_hammer(candle) is False


def test_candle_with_no_range_is_not_a_hammer():
    candle = make_candle(open_=100, high=100, low=100, close=100)

    assert is_hammer(candle) is False


def test_candle_with_no_body_is_not_a_hammer():
    candle = make_candle(open_=100, high=100.1, low=96, close=100)

    assert is_hammer(candle) is False


def test_lower_wick_threshold_can_be_changed():
    candle = make_candle(open_=99, high=100, low=97, close=100)  # wick = 2 x body

    assert is_hammer(candle, min_lower_wick_to_body=2.0) is True
    assert is_hammer(candle, min_lower_wick_to_body=3.0) is False


def test_invalid_thresholds_are_rejected():
    candle = make_candle(open_=99, high=100, low=97, close=100)

    with pytest.raises(ValueError):
        is_hammer(candle, min_lower_wick_to_body=0)
    with pytest.raises(ValueError):
        is_hammer(candle, max_upper_wick_to_range=-0.1)
    with pytest.raises(ValueError):
        is_hammer(candle, max_upper_wick_to_range=1.5)