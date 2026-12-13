"""Tests for swing high and swing low detection, using hand-checked series."""

import pytest

from app.analysis.support_resistance import find_pivots


def test_finds_swing_highs_and_swing_lows():
    highs = [1, 2, 5, 3, 2, 4, 6, 4, 3]
    lows = [5, 4, 3, 4, 5, 2, 3, 4, 5]

    pivots = find_pivots(highs, lows, window=2)

    assert pivots.highs == [2, 6]
    assert pivots.lows == [2, 5]


def test_flat_top_is_counted_once():
    highs = [1, 3, 5, 5, 2, 1, 0.5]
    lows = [10] * 7

    assert find_pivots(highs, lows, window=2).highs == [2]


def test_flat_bottom_is_counted_once():
    highs = [1] * 7
    lows = [9, 7, 5, 5, 8, 9, 10]

    assert find_pivots(highs, lows, window=2).lows == [2]


def test_series_too_short_for_the_window_has_no_pivots():
    pivots = find_pivots([1, 2, 3, 4], [1, 2, 3, 4], window=2)

    assert pivots.highs == []
    assert pivots.lows == []


def test_latest_candles_cannot_be_pivots_until_they_are_confirmed():
    highs = [1, 2, 3, 4, 10]
    lows = [1, 2, 3, 4, 10]

    assert find_pivots(highs, lows, window=2).highs == []


def test_invalid_window_is_rejected():
    with pytest.raises(ValueError):
        find_pivots([1, 2, 3], [1, 2, 3], window=0)


def test_highs_and_lows_must_have_the_same_length():
    with pytest.raises(ValueError):
        find_pivots([1, 2, 3], [1, 2], window=1)