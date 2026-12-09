"""Tries several data providers in order until one succeeds."""

import logging
from dataclasses import dataclass

from app.data.models import Candle
from app.data.provider import DataProvider, DataProviderError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CandleResult:
    """Candles together with the name of the provider that supplied them."""

    candles: list[Candle]
    source: str


class DataManager:
    """Fetches candles from the first provider that works."""

    def __init__(self, providers: list[DataProvider]) -> None:
        if not providers:
            raise ValueError("At least one provider is required.")
        self._providers = providers

    def get_daily_candles(self, symbol: str, years: int = 5) -> CandleResult:
        errors: list[str] = []

        for provider in self._providers:
            try:
                candles = provider.get_daily_candles(symbol, years)
            except DataProviderError as error:
                logger.warning("Provider %s failed: %s", provider.name, error)
                errors.append(f"{provider.name}: {error}")
                continue
            return CandleResult(candles=candles, source=provider.name)

        raise DataProviderError(
            f"All providers failed for {symbol}. " + " | ".join(errors)
        )