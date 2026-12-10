"""Tests for technical indicators, checked against hand-calculated values."""

import pytest

from app.analysis.indicators import atr, sma, true_range

# Hand-worked example used for true range and ATR:
#   day 0: high 10, low 8,  close 9   -> TR = 10 - 8 = 2 (no previous close)
#   day 1: high 13, low 11, close 12  -> TR = max(2, |13 - 9|, |11 - 9|) = 4
#   day 2: high 12, low 10, close 11  -> TR = max(2, |12 - 12|, |10 - 12|) = 2
#   day 3: high 15, low 11, close 14  -> TR = max(4, |15 - 11|, |11 - 11|) = 4
HIGHS = [10.0, 13.0, 12.0, 15.0]
LOWS = [8.0, 11.0, 10.0, 11.0]
CLOSES = [9.0, 12.0, 11.0, 14.0]


def test_sma_matches_hand_calculation():
    # (10 + 11 + 12) / 3 = 11 and (11 + 12 + 13) / 3 = 12
    assert sma([10.0, 11.0, 12.0, 13.0], period=3) == [None, None, 11.0, 12.0]


def test_sma_window_drops_the_oldest_value():
    # (2 + 4) / 2 = 3, (4 + 6) / 2 = 5, (6 + 8) / 2 = 7, (8 + 10) / 2 = 9
    assert sma([2.0, 4.0, 6.0, 8.0, 10.0], period=2) == [None, 3.0, 5.0, 7.0, 9.0]


def test_sma_with_period_one_returns_the_values():
    assert sma([5.0, 7.0], period=1) == [5.0, 7.0]


def test_sma_with_period_longer_than_data_is_all_none():
    assert sma([1.0, 2.0], period=5) == [None, None]


def test_sma_of_empty_input_is_empty():
    assert sma([], period=3) == []


def test_sma_rejects_a_period_below_one():
    with pytest.raises(ValueError):
        sma([1.0, 2.0], period=0)


def test_true_range_matches_hand_calculation():
    assert true_range(HIGHS, LOWS, CLOSES) == [2.0, 4.0, 2.0, 4.0]


def test_true_range_captures_a_gap_down():
    # Previous close 20, then the day trades only between 14 and 15:
    # max(1, |15 - 20|, |14 - 20|) = 6
    assert true_range([21.0, 15.0], [19.0, 14.0], [20.0, 14.5]) == [2.0, 6.0]


def test_atr_matches_hand_calculation():
    result = atr(HIGHS, LOWS, CLOSES, period=3)

    # First ATR = (2 + 4 + 2) / 3 = 8 / 3
    # Next ATR  = (8/3 * 2 + 4) / 3 = 28 / 9
    assert result[:2] == [None, None]
    assert result[2] == pytest.approx(8 / 3)
    assert result[3] == pytest.approx(28 / 9)


def test_atr_is_all_none_when_data_is_shorter_than_period():
    assert atr([11.0, 12.0], [9.0, 10.0], [10.0, 11.0], period=3) == [None, None]


def test_atr_of_a_constant_range_equals_that_range():
    highs = [11.0] * 5
    lows = [10.0] * 5
    closes = [10.5] * 5

    result = atr(highs, lows, closes, period=3)

    assert result[:2] == [None, None]
    assert result[2:] == [pytest.approx(1.0)] * 3


def test_atr_rejects_inputs_of_different_length():
    with pytest.raises(ValueError):
        atr([11.0, 12.0], [10.0], [10.5, 11.5], period=2)


def test_atr_rejects_a_period_below_one():
    with pytest.raises(ValueError):
        atr([11.0], [10.0], [10.5], period=0)