"""Market data provider backed by Yahoo Finance (yfinance)."""

import logging

import yfinance as yf
from pydantic import ValidationError

from app.data.models import Candle
from app.data.provider import DataProvider, DataProviderError

logger = logging.getLogger(__name__)


class YFinanceProvider(DataProvider):
    """Fetches NSE daily candles from Yahoo Finance."""

    name = "yfinance"

    def get_daily_candles(self, symbol: str, years: int = 5) -> list[Candle]:
        ticker = f"{symbol.strip().upper()}.NS"

        try:
            frame = yf.Ticker(ticker).history(
                period=f"{years}y", interval="1d", auto_adjust=True
            )
        except Exception as error:
            raise DataProviderError(
                f"yfinance request failed for {ticker}: {error}"
            ) from error

        if frame.empty:
            raise DataProviderError(f"yfinance returned no data for {ticker}.")

        candles: list[Candle] = []
        skipped = 0
        for timestamp, row in frame.iterrows():
            try:
                volume = int(row["Volume"])
                if volume == 0:
                    # Zero volume means no real trading data for that day.
                    skipped += 1
                    continue
                candles.append(
                    Candle(
                        day=timestamp.date(),
                        open=round(float(row["Open"]), 2),
                        high=round(float(row["High"]), 2),
                        low=round(float(row["Low"]), 2),
                        close=round(float(row["Close"]), 2),
                        volume=volume,
                    )
                )
            except (ValidationError, ValueError):
                skipped += 1

        if skipped:
            logger.warning("Skipped %d invalid rows for %s.", skipped, ticker)
        if not candles:
            raise DataProviderError(f"No valid candles for {ticker}.")

        return candles