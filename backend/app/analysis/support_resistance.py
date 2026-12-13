"""Support and resistance levels found from swing highs and swing lows."""

from typing import NamedTuple


class Pivots(NamedTuple):
    """Indexes of swing highs and swing lows in a price series."""

    highs: list[int]
    lows: list[int]


def find_pivots(
    highs: list[float], lows: list[float], window: int = 3
) -> Pivots:
    """Find swing highs and swing lows.

    A swing high is a candle whose high is strictly above the highs of the
    ``window`` candles before it and at least equal to the highs of the
    ``window`` candles after it. A swing low is the mirror image. The
    asymmetry makes a flat top or bottom count once, at its first candle.

    A pivot is only confirmed once ``window`` later candles exist, so the
    latest ``window`` candles are never pivots. This avoids look-ahead bias.
    """
    if window < 1:
        raise ValueError("Window must be at least 1.")
    if len(highs) != len(lows):
        raise ValueError("Highs and lows must have the same length.")

    pivot_highs: list[int] = []
    pivot_lows: list[int] = []
    for index in range(window, len(highs) - window):
        before_highs = highs[index - window : index]
        after_highs = highs[index + 1 : index + 1 + window]
        if highs[index] > max(before_highs) and highs[index] >= max(after_highs):
            pivot_highs.append(index)

        before_lows = lows[index - window : index]
        after_lows = lows[index + 1 : index + 1 + window]
        if lows[index] < min(before_lows) and lows[index] <= min(after_lows):
            pivot_lows.append(index)

    return Pivots(pivot_highs, pivot_lows)