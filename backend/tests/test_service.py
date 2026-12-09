"""Tests for the cache-aside CandleService."""

from datetime import date, timedelta

import pytest

from app.data.cache import CandleCache
from app.data.manager import DataManager
from app.data.models import Candle
from app.data.provider import DataProvider, DataProviderError
from app.data.service import CandleService


class CountingProvider(DataProvider):
    """Returns one candle and counts how often it is asked."""

    name = "counting"

    def __init__(self) -> None:
        self.calls = 0

    def get_daily_candles(self, symbol: str, years: int = 5) -> list[Candle]:
        self.calls += 1
        return [
            Candle(
                day=date.today(),
                open=82.0,
                high=83.0,
                low=81.5,
                close=82.4,
                volume=150000,
            )
        ]


class BrokenProvider(DataProvider):
    """Always fails."""

    name = "broken"

    def get_daily_candles(self, symbol: str, years: int = 5) -> list[Candle]:
        raise DataProviderError("service unavailable")


@pytest.fixture
def cache(tmp_path) -> CandleCache:
    return CandleCache(tmp_path / "service.db")


def test_second_request_is_served_from_cache(cache):
    provider = CountingProvider()
    service = CandleService(DataManager([provider]), cache)

    first = service.get_daily_candles("GOLDBEES", years=1)
    second = service.get_daily_candles("GOLDBEES", years=1)

    assert provider.calls == 1
    assert first.source == "counting"
    assert second.source == "counting"
    assert len(second.candles) == 1


def test_stale_cache_triggers_a_new_fetch(cache):
    provider = CountingProvider()
    # A negative max age makes every cached entry stale.
    service = CandleService(
        DataManager([provider]), cache, max_age=timedelta(seconds=-1)
    )

    service.get_daily_candles("GOLDBEES", years=1)
    service.get_daily_candles("GOLDBEES", years=1)

    assert provider.calls == 2


def test_longer_history_request_triggers_a_new_fetch(cache):
    provider = CountingProvider()
    service = CandleService(DataManager([provider]), cache)

    service.get_daily_candles("GOLDBEES", years=1)
    service.get_daily_candles("GOLDBEES", years=5)

    assert provider.calls == 2


def test_failed_fetch_is_not_cached(cache):
    service = CandleService(DataManager([BrokenProvider()]), cache)

    with pytest.raises(DataProviderError):
        service.get_daily_candles("GOLDBEES", years=1)

    assert cache.get_fresh("GOLDBEES", 1, timedelta(hours=6)) is None