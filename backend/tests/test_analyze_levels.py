"""Tests for the support and resistance around the latest price."""

from datetime import date, timedelta

import pytest

from app.analysis.support_resistance import analyze_levels
from app.data.models import Candle

START = date(2024, 3, 1)

HIGHS = [10, 12, 10, 12, 10, 12, 10, 12, 10, 11]
LOWS = [8, 9, 7, 9, 7, 9, 5, 9, 5, 10]


def build(highs: list[float], lows: list[float]) -> list[Candle]:
    """One candle per day, opening and closing at the middle of its range."""
    candles = []
    for index, (high, low) in enumerate(zip(highs, lows)):
        middle = (high + low) / 2
        candles.append(
            Candle(
                day=START + timedelta(days=index),
                open=middle,
                high=high,
                low=low,
                close=middle,
                volume=1000,
            )
        )
    return candles


def test_levels_below_the_price_are_support_and_above_are_resistance():
    result = analyze_levels(build(HIGHS, LOWS), window=1)

    assert result.price == 10.5
    assert [level.price for level in result.supports] == [
        pytest.approx(7),
        pytest.approx(5),
    ]
    assert [level.touches for level in result.supports] == [2, 2]
    assert [level.price for level in result.resistances] == [pytest.approx(12)]
    assert result.resistances[0].touches == 4


def test_a_broken_resistance_becomes_support():
    highs = HIGHS[:-1] + [21]
    lows = LOWS[:-1] + [20]

    result = analyze_levels(build(highs, lows), window=1)

    assert result.price == 20.5
    assert [level.price for level in result.supports] == [
        pytest.approx(12),
        pytest.approx(7),
        pytest.approx(5),
    ]
    assert result.resistances == []


def test_no_levels_when_history_is_too_short():
    result = analyze_levels(build([10, 11, 12], [9, 10, 11]), window=3)

    assert result.supports == []
    assert result.resistances == []


def test_at_least_one_candle_is_required():
    with pytest.raises(ValueError):
        analyze_levels([])