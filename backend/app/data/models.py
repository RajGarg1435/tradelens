"""Data models shared by every market data provider."""

import math
from datetime import date

from pydantic import BaseModel, model_validator


class Candle(BaseModel):
    """One daily OHLCV candle for a single instrument."""

    day: date
    open: float
    high: float
    low: float
    close: float
    volume: int

    @model_validator(mode="after")
    def check_price_consistency(self) -> "Candle":
        """Reject candles whose prices cannot exist in a real market."""
        prices = (self.open, self.high, self.low, self.close)
        if not all(math.isfinite(price) for price in prices):
            raise ValueError("Prices must be finite numbers.")
        if min(prices) <= 0:
            raise ValueError("Prices must be positive.")
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("High must be the highest price of the day.")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("Low must be the lowest price of the day.")
        if self.volume < 0:
            raise ValueError("Volume cannot be negative.")
        return self