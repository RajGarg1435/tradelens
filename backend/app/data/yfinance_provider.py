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
                candles.append(
                    Candle(
                        day=timestamp.date(),
                        open=row["Open"],
                        high=row["High"],
                        low=row["Low"],
                        close=row["Close"],
                        volume=int(row["Volume"]),
                    )
                )
            except (ValidationError, ValueError):
                skipped += 1

        if skipped:
            logger.warning("Skipped %d invalid rows for %s.", skipped, ticker)
        if not candles:
            raise DataProviderError(f"No valid candles for {ticker}.")

        return candles