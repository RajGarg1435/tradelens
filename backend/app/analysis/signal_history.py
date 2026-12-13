"""Day-by-day signal history for backtesting, built without look-ahead."""

from dataclasses import dataclass
from datetime import date

from app.analysis.indicator_rows import build_indicator_rows
from app.analysis.pattern_scan import scan_patterns
from app.analysis.signal import DEFAULT_THRESHOLD, build_signal
from app.analysis.support_resistance import analyze_levels
from app.data.models import Candle


@dataclass(frozen=True)
class SignalPoint:
    """The signal that was available at the close of one trading day.

    ``atr`` is the ATR (14) on that day, or None when there is not enough
    history. A backtest uses it to place the stop-loss and target.
    """

    day: date
    close: float
    label: str
    score: int
    atr: float | None


def build_signal_history(
    candles: list[Candle], threshold: int = DEFAULT_THRESHOLD
) -> list[SignalPoint]:
    """Return the signal for every candle, using only data up to that day.

    Indicators and candlestick patterns only look backwards, so they can be
    computed once for the whole series. Support and resistance levels need
    later candles to confirm a swing point, so they are recomputed for each
    day from the candles up to that day. This keeps future prices out of
    past signals (no look-ahead bias).
    """
    if not candles:
        raise ValueError("At least one candle is required.")

    rows = build_indicator_rows(candles)
    matches = scan_patterns(candles)

    history: list[SignalPoint] = []
    for index, row in enumerate(rows):
        levels = analyze_levels(candles[: index + 1])
        signal = build_signal(row, matches, levels, threshold)
        history.append(
            SignalPoint(
                day=row.day,
                close=row.close,
                label=signal.label,
                score=signal.score,
                atr=row.atr_14,
            )
        )
    return history