"""Tests for MACD, using hand-calculated values with small periods."""

import pytest

from app.analysis.indicators import macd

CLOSES = [1, 2, 4, 7, 11, 16]


def test_macd_line_matches_hand_calculated_values():
    result = macd(CLOSES, fast_period=2, slow_period=3, signal_period=2)

    assert result.macd[:2] == [None, None]
    assert result.macd[2] == pytest.approx(5 / 6)
    assert result.macd[3] == pytest.approx(19 / 18)
    assert result.macd[4] == pytest.approx(38 / 27)
    assert result.macd[5] == pytest.approx(593 / 324)


def test_signal_line_matches_hand_calculated_values():
    result = macd(CLOSES, fast_period=2, slow_period=3, signal_period=2)

    assert result.signal[:3] == [None, None, None]
    assert result.signal[3] == pytest.approx(17 / 18)
    assert result.signal[4] == pytest.approx(203 / 162)
    assert result.signal[5] == pytest.approx(398 / 243)


def test_histogram_matches_hand_calculated_values():
    result = macd(CLOSES, fast_period=2, slow_period=3, signal_period=2)

    assert result.histogram[:3] == [None, None, None]
    assert result.histogram[3] == pytest.approx(1 / 9)
    assert result.histogram[4] == pytest.approx(25 / 162)
    assert result.histogram[5] == pytest.approx(187 / 972)


def test_all_series_have_same_length_as_input():
    result = macd(CLOSES, fast_period=2, slow_period=3, signal_period=2)

    assert len(result.macd) == len(CLOSES)
    assert len(result.signal) == len(CLOSES)
    assert len(result.histogram) == len(CLOSES)


def test_signal_is_none_when_history_is_too_short_for_it():
    result = macd([1, 2, 4], fast_period=2, slow_period=3, signal_period=2)

    assert result.macd[2] == pytest.approx(5 / 6)
    assert result.signal == [None, None, None]
    assert result.histogram == [None, None, None]


def test_everything_is_none_when_history_is_shorter_than_slow_period():
    result = macd([1, 2], fast_period=2, slow_period=3, signal_period=2)

    assert result.macd == [None, None]
    assert result.signal == [None, None]
    assert result.histogram == [None, None]


def test_macd_of_constant_prices_is_zero():
    result = macd([5] * 8, fast_period=2, slow_period=3, signal_period=2)

    assert result.macd[2:] == [pytest.approx(0.0)] * 6
    assert result.histogram[3:] == [pytest.approx(0.0)] * 5


def test_macd_uses_standard_default_periods():
    closes = list(range(1, 41))

    result = macd(closes)

    assert result.macd[24] is None
    assert result.macd[25] is not None
    assert result.signal[32] is None
    assert result.signal[33] is not None


def test_macd_rejects_fast_period_not_below_slow_period():
    with pytest.raises(ValueError):
        macd(CLOSES, fast_period=3, slow_period=3, signal_period=2)


def test_macd_rejects_invalid_periods():
    with pytest.raises(ValueError):
        macd(CLOSES, fast_period=0, slow_period=3, signal_period=2)
    with pytest.raises(ValueError):
        macd(CLOSES, fast_period=2, slow_period=3, signal_period=0)