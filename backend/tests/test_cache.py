"""Tests for the SQLite candle cache."""

from datetime import date, datetime, timedelta

import pytest

from app.data.cache import IST, CandleCache
from app.data.models import Candle

NOW = datetime(2026, 12, 9, 12, 0, tzinfo=IST)
MAX_AGE = timedelta(hours=6)


def make_candle(day: date, close: float = 82.4) -> Candle:
    return Candle(
        day=day,
        open=82.0,
        high=83.0,
        low=81.5,
        close=close,
        volume=150000,
    )


@pytest.fixture
def cache(tmp_path) -> CandleCache:
    return CandleCache(tmp_path / "test.db")


def test_saved_candles_are_returned_with_their_source(cache):
    candles = [make_candle(date(2026, 12, 1)), make_candle(date(2026, 12, 2))]
    cache.save("GOLDBEES", candles, source="yfinance", years=1, now=NOW)

    result = cache.get_fresh("GOLDBEES", years=1, max_age=MAX_AGE, now=NOW)

    assert result is not None
    assert result.source == "yfinance"
    assert [candle.day for candle in result.candles] == [
        date(2026, 12, 1),
        date(2026, 12, 2),
    ]


def test_unknown_symbol_returns_none(cache):
    assert cache.get_fresh("GOLDBEES", years=1, max_age=MAX_AGE, now=NOW) is None


def test_stale_cache_returns_none(cache):
    cache.save("GOLDBEES", [make_candle(date(2026, 12, 1))], "yfinance", 1, now=NOW)

    later = NOW + timedelta(hours=7)

    assert cache.get_fresh("GOLDBEES", 1, MAX_AGE, now=later) is None


def test_cache_just_inside_max_age_is_still_fresh(cache):
    cache.save("GOLDBEES", [make_candle(date(2026, 12, 1))], "yfinance", 1, now=NOW)

    later = NOW + timedelta(hours=5, minutes=59)

    assert cache.get_fresh("GOLDBEES", 1, MAX_AGE, now=later) is not None


def test_cache_with_fewer_years_than_requested_returns_none(cache):
    cache.save("GOLDBEES", [make_candle(date(2026, 12, 1))], "yfinance", 1, now=NOW)

    assert cache.get_fresh("GOLDBEES", 5, MAX_AGE, now=NOW) is None


def test_symbol_lookup_ignores_case_and_spaces(cache):
    cache.save(" goldbees ", [make_candle(date(2026, 12, 1))], "yfinance", 1, now=NOW)

    assert cache.get_fresh("GOLDBEES", 1, MAX_AGE, now=NOW) is not None


def test_duplicate_dates_are_stored_once(cache):
    candles = [
        make_candle(date(2026, 12, 1), close=82.0),
        make_candle(date(2026, 12, 1), close=82.4),
    ]
    cache.save("GOLDBEES", candles, "yfinance", 1, now=NOW)

    result = cache.get_fresh("GOLDBEES", 1, MAX_AGE, now=NOW)

    assert len(result.candles) == 1
    assert result.candles[0].close == 82.4


def test_new_save_replaces_old_candles(cache):
    cache.save("GOLDBEES", [make_candle(date(2026, 12, 1))], "yfinance", 1, now=NOW)
    cache.save("GOLDBEES", [make_candle(date(2026, 12, 2))], "groww", 1, now=NOW)

    result = cache.get_fresh("GOLDBEES", 1, MAX_AGE, now=NOW)

    assert result.source == "groww"
    assert [candle.day for candle in result.candles] == [date(2026, 12, 2)]


def test_data_survives_reopening_the_database(tmp_path):
    path = tmp_path / "persist.db"
    CandleCache(path).save(
        "GOLDBEES", [make_candle(date(2026, 12, 1))], "yfinance", 1, now=NOW
    )

    reopened = CandleCache(path)

    assert reopened.get_fresh("GOLDBEES", 1, MAX_AGE, now=NOW) is not None