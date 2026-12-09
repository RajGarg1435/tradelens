"""Tests for the market data models."""

from datetime import date

import pytest
from pydantic import ValidationError

from app.data.models import Candle


def make_candle(**overrides) -> Candle:
    """Build a valid candle, optionally overriding individual fields."""
    values = {
        "day": date(2026, 12, 2),
        "open": 82.0,
        "high": 83.0,
        "low": 81.5,
        "close": 82.4,
        "volume": 150000,
    }
    values.update(overrides)
    return Candle(**values)


def test_valid_candle_is_accepted():
    candle = make_candle()
    assert candle.close == 82.4


def test_high_below_close_is_rejected():
    with pytest.raises(ValidationError):
        make_candle(high=82.0, close=82.4)


def test_low_above_open_is_rejected():
    with pytest.raises(ValidationError):
        make_candle(low=82.5, open=82.0)


def test_non_positive_price_is_rejected():
    with pytest.raises(ValidationError):
        make_candle(low=0)


def test_negative_volume_is_rejected():
    with pytest.raises(ValidationError):
        make_candle(volume=-1)

def test_nan_price_is_rejected():
    with pytest.raises(ValidationError):
        make_candle(high=float("nan"))