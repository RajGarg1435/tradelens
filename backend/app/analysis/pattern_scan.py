"""Scan candles for patterns and judge each one against the prior trend."""

from dataclasses import dataclass
from datetime import date

from app.analysis.patterns import (
    is_bearish_engulfing,
    is_bullish_engulfing,
    is_doji,
    is_hammer,
)
from app.data.models import Candle


@dataclass(frozen=True)
class PatternMatch:
    """One pattern found on one trading day.

    ``trend`` is the market direction before the candle ("up", "down" or
    "sideways"), or None when there is not enough history to judge it.
    """

    day: date
    pattern: str
    bias: str
    trend: str | None


def trend_before(
    candles: list[Candle], index: int, lookback: int, min_move: float
) -> str | None:
    """Direction of the market just before the candle at ``index``.

    Compares the previous close with the close ``lookback`` candles earlier.
    The candle at ``index`` is not part of its own trend.
    """
    start = index - 1 - lookback
    if start < 0:
        return None

    change = (candles[index - 1].close - candles[start].close) / (
        candles[start].close
    )
    if change >= min_move:
        return "up"
    if change <= -min_move:
        return "down"
    return "sideways"


def scan_patterns(
    candles: list[Candle],
    lookback: int = 5,
    min_trend_move: float = 0.02,
    ignore_days: set[date] | None = None,
) -> list[PatternMatch]:
    """Find doji, hammer and engulfing patterns that fit their trend.

    A hammer and a bullish engulfing count only after a downtrend. A bearish
    engulfing counts only after an uptrend. A doji is always reported as
    neutral. Matches are returned in date order.

    Days in ``ignore_days`` have untrustworthy prices, for example a bad
    tick. No pattern is reported on such a day, and no engulfing pattern is
    reported when its previous candle is such a day. Closing prices are still
    used to judge the trend.
    """
    if lookback < 1:
        raise ValueError("Lookback must be at least 1.")
    if min_trend_move <= 0:
        raise ValueError("Minimum trend move must be above 0.")

    ignored = ignore_days or set()
    matches: list[PatternMatch] = []
    for index, candle in enumerate(candles):
        if candle.day in ignored:
            continue

        trend = trend_before(candles, index, lookback, min_trend_move)

        if is_doji(candle):
            matches.append(PatternMatch(candle.day, "doji", "neutral", trend))

        if trend == "down" and is_hammer(candle):
            matches.append(PatternMatch(candle.day, "hammer", "bullish", trend))

        if index == 0:
            continue
        previous = candles[index - 1]
        if previous.day in ignored:
            continue

        if trend == "down" and is_bullish_engulfing(previous, candle):
            matches.append(
                PatternMatch(candle.day, "bullish_engulfing", "bullish", trend)
            )
        if trend == "up" and is_bearish_engulfing(previous, candle):
            matches.append(
                PatternMatch(candle.day, "bearish_engulfing", "bearish", trend)
            )

    return matches