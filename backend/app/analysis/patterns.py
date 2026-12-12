"""Candlestick pattern detection."""

from app.data.models import Candle


def is_doji(candle: Candle, max_body_ratio: float = 0.1) -> bool:
    """Return True when the candle body is tiny compared with its range.

    A doji has an open and close that are almost equal, which shows
    indecision between buyers and sellers. A candle with no range carries no
    information, so it is not treated as a doji.
    """
    if not 0 < max_body_ratio <= 1:
        raise ValueError("Maximum body ratio must be above 0 and at most 1.")

    candle_range = candle.high - candle.low
    if candle_range == 0:
        return False

    body = abs(candle.close - candle.open)
    return body <= max_body_ratio * candle_range