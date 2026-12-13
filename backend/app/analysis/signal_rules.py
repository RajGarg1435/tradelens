"""Rule-based signal components.

Each component looks at one aspect of the market and casts a vote: +1 for
bullish, -1 for bearish and 0 for neutral. A short reason explains the vote,
so the final signal can always be explained to the user.
"""

from dataclasses import dataclass

from app.analysis.indicator_rows import IndicatorRow

RSI_OVERSOLD = 30.0
RSI_OVERBOUGHT = 70.0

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