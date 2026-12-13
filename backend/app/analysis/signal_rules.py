"""Rule-based signal components.

Each component looks at one aspect of the market and casts a vote: +1 for
bullish, -1 for bearish and 0 for neutral. A short reason explains the vote,
so the final signal can always be explained to the user.
"""

from dataclasses import dataclass
from datetime import date

from app.analysis.indicator_rows import IndicatorRow
from app.analysis.pattern_scan import PatternMatch
from app.analysis.support_resistance import SupportResistance

RSI_OVERSOLD = 30.0
RSI_OVERBOUGHT = 70.0
PATTERN_MAX_AGE_DAYS = 3
LEVEL_DISTANCE_IN_ATR = 1.0

NOT_ENOUGH_HISTORY = "Not enough history yet."


@dataclass(frozen=True)
class SignalComponent:
    """One vote in the signal: a name, a score of -1, 0 or +1, and a reason."""

    name: str
    score: int
    reason: str


def trend_component(row: IndicatorRow) -> SignalComponent:
    """Vote on the trend using the 50-day and 200-day moving averages."""
    if row.sma_50 is None or row.sma_200 is None:
        return SignalComponent("Trend", 0, NOT_ENOUGH_HISTORY)

    if row.close > row.sma_50 > row.sma_200:
        return SignalComponent(
            "Trend",
            1,
            "Price is above the 50-day and 200-day averages (uptrend).",
        )
    if row.close < row.sma_50 < row.sma_200:
        return SignalComponent(
            "Trend",
            -1,
            "Price is below the 50-day and 200-day averages (downtrend).",
        )
    return SignalComponent(
        "Trend", 0, "Price and the moving averages do not agree on a trend."
    )


def rsi_component(row: IndicatorRow) -> SignalComponent:
    """Vote on momentum extremes using RSI (14)."""
    if row.rsi_14 is None:
        return SignalComponent("RSI", 0, NOT_ENOUGH_HISTORY)

    if row.rsi_14 < RSI_OVERSOLD:
        return SignalComponent(
            "RSI",
            1,
            f"RSI is {row.rsi_14:.1f}, below {RSI_OVERSOLD:.0f} (oversold).",
        )
    if row.rsi_14 > RSI_OVERBOUGHT:
        return SignalComponent(
            "RSI",
            -1,
            f"RSI is {row.rsi_14:.1f}, above {RSI_OVERBOUGHT:.0f} (overbought).",
        )
    return SignalComponent(
        "RSI", 0, f"RSI is {row.rsi_14:.1f}, in the neutral range."
    )


def macd_component(row: IndicatorRow) -> SignalComponent:
    """Vote on momentum direction using the MACD histogram."""
    if row.macd_histogram is None:
        return SignalComponent("MACD", 0, NOT_ENOUGH_HISTORY)

    if row.macd_histogram > 0:
        return SignalComponent(
            "MACD", 1, "MACD is above its signal line (momentum is rising)."
        )
    if row.macd_histogram < 0:
        return SignalComponent(
            "MACD", -1, "MACD is below its signal line (momentum is falling)."
        )
    return SignalComponent("MACD", 0, "MACD is level with its signal line.")


def _describe_patterns(matches: list[PatternMatch]) -> str:
    """List patterns as 'hammer on 2024-06-07, ...'."""
    return ", ".join(
        f"{match.pattern.replace('_', ' ')} on {match.day.isoformat()}"
        for match in matches
    )


def pattern_component(
    matches: list[PatternMatch],
    as_of: date,
    max_age_days: int = PATTERN_MAX_AGE_DAYS,
) -> SignalComponent:
    """Vote on recent candlestick patterns.

    Only patterns from the last ``max_age_days`` calendar days up to and
    including ``as_of`` count. Bullish patterns alone vote +1, bearish
    patterns alone vote -1, and anything else (none, only a doji, or both
    directions) votes 0.
    """
    recent = [
        match for match in matches if 0 <= (as_of - match.day).days <= max_age_days
    ]
    bullish = [match for match in recent if match.bias == "bullish"]
    bearish = [match for match in recent if match.bias == "bearish"]

    if bullish and not bearish:
        return SignalComponent(
            "Patterns", 1, f"Bullish pattern: {_describe_patterns(bullish)}."
        )
    if bearish and not bullish:
        return SignalComponent(
            "Patterns", -1, f"Bearish pattern: {_describe_patterns(bearish)}."
        )
    if bullish and bearish:
        return SignalComponent(
            "Patterns", 0, "Bullish and bearish patterns cancel each other out."
        )
    return SignalComponent(
        "Patterns",
        0,
        f"No directional candlestick pattern in the last {max_age_days} days.",
    )


def levels_component(
    levels: SupportResistance, atr: float | None
) -> SignalComponent:
    """Vote on how close the price is to support or resistance.

    "Close" means within ``LEVEL_DISTANCE_IN_ATR`` times the ATR, so the
    rule scales with how much the instrument normally moves in a day. Being
    close to support votes +1, close to resistance votes -1, and being close
    to both or to neither votes 0.
    """
    if atr is None:
        return SignalComponent("Levels", 0, NOT_ENOUGH_HISTORY)

    reach = atr * LEVEL_DISTANCE_IN_ATR
    near_support = (
        levels.supports[0]
        if levels.supports and levels.price - levels.supports[0].price <= reach
        else None
    )
    near_resistance = (
        levels.resistances[0]
        if levels.resistances
        and levels.resistances[0].price - levels.price <= reach
        else None
    )

    if near_support and not near_resistance:
        return SignalComponent(
            "Levels",
            1,
            f"Price {levels.price:.2f} is close to support at "
            f"{near_support.price:.2f}.",
        )
    if near_resistance and not near_support:
        return SignalComponent(
            "Levels",
            -1,
            f"Price {levels.price:.2f} is close to resistance at "
            f"{near_resistance.price:.2f}.",
        )
    if near_support and near_resistance:
        return SignalComponent(
            "Levels", 0, "Price is squeezed between support and resistance."
        )
    return SignalComponent(
        "Levels", 0, "Price is not close to a support or resistance level."
    )