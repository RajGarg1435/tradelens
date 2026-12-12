"""Tests for dropping today's unfinished candle while the market is open."""

from datetime import date, datetime, timezone

import pytest

from app.data.cache import IST
from app.data.market_hours import drop_incomplete_candle
from app.data.models import Candle


def make_candle(day: date) -> Candle:
    return Candle(
        day=day, open=100, high=101, low=99, close=100.5, volume=1000
    )


FRIDAY = date(2026, 12, 11)
MONDAY = date(2026, 12, 14)


def test_todays_candle_is_dropped_while_the_market_is_open():
    candles = [make_candle(FRIDAY), make_candle(MONDAY)]
    now = datetime(2026, 12, 14, 11, 0, tzinfo=IST)

    assert drop_incomplete_candle(candles, now) == [candles[0]]


def test_todays_candle_is_kept_after_the_market_closes():
    candles = [make_candle(FRIDAY), make_candle(MONDAY)]
    now = datetime(2026, 12, 14, 16, 0, tzinfo=IST)

    assert drop_incomplete_candle(candles, now) == candles


def test_todays_candle_is_kept_exactly_at_closing_time():
    candles = [make_candle(FRIDAY), make_candle(MONDAY)]
    now = datetime(2026, 12, 14, 15, 30, tzinfo=IST)

    assert drop_incomplete_candle(candles, now) == candles


def test_earlier_candles_are_always_kept():
    candles = [make_candle(FRIDAY)]
    now = datetime(2026, 12, 14, 11, 0, tzinfo=IST)

    assert drop_incomplete_candle(candles, now) == candles


def test_time_in_another_timezone_is_converted_to_ist():
    candles = [make_candle(FRIDAY), make_candle(MONDAY)]
    now = datetime(2026, 12, 14, 5, 30, tzinfo=timezone.utc)  # 11:00 IST

    assert drop_incomplete_candle(candles, now) == [candles[0]]


def test_empty_input_returns_empty_list():
    now = datetime(2026, 12, 14, 11, 0, tzinfo=IST)

    assert drop_incomplete_candle([], now) == []


def test_input_list_is_not_modified():
    candles = [make_candle(FRIDAY), make_candle(MONDAY)]
    now = datetime(2026, 12, 14, 11, 0, tzinfo=IST)

    drop_incomplete_candle(candles, now)

    assert len(candles) == 2


def test_naive_datetime_is_rejected():
    candles = [make_candle(MONDAY)]

    with pytest.raises(ValueError):
        drop_incomplete_candle(candles, datetime(2026, 12, 14, 11, 0))