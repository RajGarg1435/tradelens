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


def is_hammer(
    candle: Candle,
    min_lower_wick_to_body: float = 2.0,
    max_upper_wick_to_range: float = 0.1,
) -> bool:
    """Return True when the candle has the shape of a hammer.

    A hammer has a small body near the top of the candle, a lower wick at
    least ``min_lower_wick_to_body`` times the body, and almost no upper wick.
    This checks the shape only. Whether it follows a downtrend is a separate
    question for the caller.
    """
    if min_lower_wick_to_body <= 0:
        raise ValueError("Minimum lower wick to body ratio must be above 0.")
    if not 0 <= max_upper_wick_to_range <= 1:
        raise ValueError("Maximum upper wick ratio must be between 0 and 1.")

    candle_range = candle.high - candle.low
    body = abs(candle.close - candle.open)
    if candle_range == 0 or body == 0:
        return False

    lower_wick = min(candle.open, candle.close) - candle.low
    upper_wick = candle.high - max(candle.open, candle.close)
    return (
        lower_wick >= min_lower_wick_to_body * body
        and upper_wick <= max_upper_wick_to_range * candle_range
    )


def _body_size(candle: Candle) -> float:
    """Absolute distance between the open and the close."""
    return abs(candle.close - candle.open)


def is_bullish_engulfing(previous: Candle, current: Candle) -> bool:
    """Return True when a green candle fully covers the previous red body.

    The current body must start at or below the previous close, end at or
    above the previous open, and be strictly larger than the previous body.
    A previous candle that is itself a doji is not counted, because
    covering a body with no real size says nothing about the market.
    """
    return (
        previous.close < previous.open
        and not is_doji(previous)
        and current.close > current.open
        and current.open <= previous.close
        and current.close >= previous.open
        and _body_size(current) > _body_size(previous)
    )


def is_bearish_engulfing(previous: Candle, current: Candle) -> bool:
    """Return True when a red candle fully covers the previous green body.

    The current body must start at or above the previous close, end at or
    below the previous open, and be strictly larger than the previous body.
    A previous candle that is itself a doji is not counted, because
    covering a body with no real size says nothing about the market.
    """
    return (
        previous.close > previous.open
        and not is_doji(previous)
        and current.close < current.open
        and current.open >= previous.close
        and current.close <= previous.open
        and _body_size(current) > _body_size(previous)
    )