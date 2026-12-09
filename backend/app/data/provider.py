"""Contract that every market data provider must follow."""

from abc import ABC, abstractmethod

from app.data.models import Candle


class DataProviderError(Exception):
    """Raised when a provider cannot return usable data."""


class DataProvider(ABC):
    """Base class for all market data sources."""

    name: str = "unknown"

    @abstractmethod
    def get_daily_candles(self, symbol: str, years: int = 5) -> list[Candle]:
        """Return daily candles for an NSE symbol, oldest first.

        Raises DataProviderError if the data cannot be fetched.
        """