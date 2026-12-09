"""Combines the provider manager and the cache into one data service."""

from datetime import timedelta

from app.data.cache import CandleCache
from app.data.manager import CandleResult, DataManager


class CandleService:
    """Returns cached candles when fresh, otherwise fetches and caches them."""

    def __init__(
        self,
        manager: DataManager,
        cache: CandleCache,
        max_age: timedelta = timedelta(hours=6),
    ) -> None:
        self._manager = manager
        self._cache = cache
        self._max_age = max_age

    def get_daily_candles(self, symbol: str, years: int = 5) -> CandleResult:
        cached = self._cache.get_fresh(symbol, years, self._max_age)
        if cached is not None:
            return cached

        result = self._manager.get_daily_candles(symbol, years)
        self._cache.save(symbol, result.candles, result.source, years)
        return result