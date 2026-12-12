"""Tests for the RSI indicator, using hand-calculated values."""

import pytest

from app.analysis.indicators import rsi


def test_rsi_matches_hand_calculated_values():
    closes = [10, 11, 12, 11, 13]

    result = rsi(closes, period=3)

    assert result[:3] == [None, None, None]
    assert result[3] == pytest.approx(200 / 3)  # RS = 2 -> 66.67
    assert result[4] == pytest.approx(500 / 6)  # RS = 5 -> 83.33


def test_rsi_has_same_length_as_input():
    closes = [10, 11, 12, 11, 13, 12, 14]

    assert len(rsi(closes, period=3)) == len(closes)


def test_rsi_returns_none_when_history_is_too_short():
    assert rsi([10, 11, 12], period=3) == [None, None, None]


def test_rsi_is_100_when_price_only_rises():
    result = rsi([10, 11, 12, 13, 14], period=3)

    assert result[3] == 100.0
    assert result[4] == 100.0


def test_rsi_is_0_when_price_only_falls():
    result = rsi([14, 13, 12, 11, 10], period=3)

    assert result[3] == 0.0
    assert result[4] == 0.0


def test_rsi_is_50_when_price_is_flat():
    result = rsi([10, 10, 10, 10, 10], period=3)

    assert result[3] == 50.0


def test_rsi_stays_between_0_and_100():
    closes = [10, 12, 9, 15, 8, 14, 7, 13, 12, 20, 5]

    values = [value for value in rsi(closes, period=3) if value is not None]

    assert all(0 <= value <= 100 for value in values)


def test_rsi_rejects_invalid_period():
    with pytest.raises(ValueError):
        rsi([10, 11, 12], period=0)