"""Tests for the exponential moving average, using hand-calculated values."""

import pytest

from app.analysis.indicators import ema


def test_ema_matches_hand_calculated_values():
    result = ema([1, 2, 3, 4, 5], period=3)

    assert result[:2] == [None, None]
    assert result[2] == pytest.approx(2.0)  # simple average seed
    assert result[3] == pytest.approx(3.0)
    assert result[4] == pytest.approx(4.0)


def test_ema_weights_recent_values_more():
    result = ema([10, 12, 11, 13], period=2)  # alpha = 2/3

    assert result[1] == pytest.approx(11.0)
    assert result[2] == pytest.approx(11.0)
    assert result[3] == pytest.approx(37 / 3)


def test_ema_has_same_length_as_input():
    values = [5, 6, 7, 8, 9, 10]

    assert len(ema(values, period=3)) == len(values)


def test_ema_returns_none_when_history_is_too_short():
    assert ema([1, 2], period=3) == [None, None]


def test_ema_of_constant_values_is_constant():
    result = ema([7, 7, 7, 7, 7], period=3)

    assert result[2:] == [pytest.approx(7.0)] * 3


def test_ema_rejects_invalid_period():
    with pytest.raises(ValueError):
        ema([1, 2, 3], period=0)