"""Tests for technical indicators, checked against hand-calculated values."""

import pytest

from app.analysis.indicators import sma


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