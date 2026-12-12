"""Combine all indicators into one row per trading day."""

from dataclasses import dataclass
from datetime import date

from app.analysis.indicators import atr, macd, rsi, sma
from app.data.models import Candle

SHORT_SMA_PERIOD = 50
LONG_SMA_PERIOD = 200
RSI_PERIOD = 14
ATR_PERIOD = 14


@dataclass(frozen=True)
class IndicatorRow:
    """Indicator values for one trading day. None means not enough history."""

    day: date
    close: float
    sma_50: float | None
    sma_200: float | None
    rsi_14: float | None
    macd: float | None
    macd_signal: float | None
    macd_histogram: float | None
    atr_14: float | None


def build_indicator_rows(candles: list[Candle]) -> list[IndicatorRow]:
    """Calculate every indicator and return one aligned row per candle."""
    closes = [candle.close for candle in candles]
    highs = [candle.high for candle in candles]
    lows = [candle.low for candle in candles]

    sma_50 = sma(closes, SHORT_SMA_PERIOD)
    sma_200 = sma(closes, LONG_SMA_PERIOD)
    rsi_14 = rsi(closes, RSI_PERIOD)
    atr_14 = atr(highs, lows, closes, ATR_PERIOD)
    macd_result = macd(closes)

    return [
        IndicatorRow(
            day=candle.day,
            close=candle.close,
            sma_50=sma_50[index],
            sma_200=sma_200[index],
            rsi_14=rsi_14[index],
            macd=macd_result.macd[index],
            macd_signal=macd_result.signal[index],
            macd_histogram=macd_result.histogram[index],
            atr_14=atr_14[index],
        )
        for index, candle in enumerate(candles)
    ]