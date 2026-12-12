"""Tests for pattern scanning with trend context."""

from datetime import date, timedelta

import pytest

from app.analysis.pattern_scan import PatternMatch, scan_patterns
from app.data.models import Candle

START = date(2026, 1, 1)


def build(specs: list[tuple[float, float, float, float]]) -> list[Candle]:
    """Build candles from (open, high, low, close) tuples, one per day."""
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


def downtrend_prefix() -> list[tuple[float, float, float, float]]:
    """Six small red candles closing 110, 108, 106, 104, 102, 100."""
    return [
        (close + 1, close + 1.3, close - 0.3, close)
        for close in (110, 108, 106, 104, 102, 100)
    ]


def uptrend_prefix() -> list[tuple[float, float, float, float]]:
    """Six small green candles closing 100, 102, 104, 106, 108, 110."""
    return [
        (close - 1, close + 0.3, close - 1.3, close)
        for close in (100, 102, 104, 106, 108, 110)
    ]


def test_hammer_after_a_downtrend_is_reported_as_bullish():
    candles = build(downtrend_prefix() + [(99.5, 100.1, 96, 100)])

    assert scan_patterns(candles) == [
        PatternMatch(
            day=START + timedelta(days=6),
            pattern="hammer",
            bias="bullish",
            trend="down",
        )
    ]


def test_hammer_shape_after_an_uptrend_is_ignored():
    candles = build(uptrend_prefix() + [(109.5, 110.1, 106, 110)])

    assert scan_patterns(candles) == []


def test_bullish_engulfing_after_a_downtrend_is_reported():
    candles = build(downtrend_prefix() + [(99.8, 101.7, 99.6, 101.5)])

    assert scan_patterns(candles) == [
        PatternMatch(
            day=START + timedelta(days=6),
            pattern="bullish_engulfing",
            bias="bullish",
            trend="down",
        )
    ]


def test_bearish_engulfing_after_an_uptrend_is_reported():
    candles = build(uptrend_prefix() + [(110.2, 110.4, 108.3, 108.5)])

    assert scan_patterns(candles) == [
        PatternMatch(
            day=START + timedelta(days=6),
            pattern="bearish_engulfing",
            bias="bearish",
            trend="up",
        )
    ]


def test_doji_is_reported_without_enough_history_for_a_trend():
    candles = build([(100, 102, 98, 100.1)])

    assert scan_patterns(candles) == [
        PatternMatch(
            day=START,
            pattern="doji",
            bias="neutral",
            trend=None,
        )
    ]


def test_matches_are_returned_in_date_order():
    candles = build(
        [
            (100, 102, 98, 100.1),
            (100, 103.2, 99.8, 103),
            (100, 102, 98, 100.1),
        ]
    )

    matches = scan_patterns(candles)

    assert [match.day for match in matches] == [
        START,
        START + timedelta(days=2),
    ]


def test_empty_input_returns_no_matches():
    assert scan_patterns([]) == []


def test_invalid_parameters_are_rejected():
    candles = build([(100, 102, 98, 100.1)])

    with pytest.raises(ValueError):
        scan_patterns(candles, lookback=0)
    with pytest.raises(ValueError):
        scan_patterns(candles, min_trend_move=0)