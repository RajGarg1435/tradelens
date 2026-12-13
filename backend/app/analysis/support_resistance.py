"""Support and resistance levels found from swing highs and swing lows."""

from dataclasses import dataclass
from typing import NamedTuple


class Pivots(NamedTuple):
    """Indexes of swing highs and swing lows in a price series."""

    highs: list[int]
    lows: list[int]


@dataclass(frozen=True)
class Level:
    """A price zone where the market turned several times.

    ``price`` is the average of the pivots in the zone, ``touches`` is how
    many pivots formed it, and ``low`` and ``high`` are the zone edges.
    """

    price: float
    touches: int
    low: float
    high: float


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


def cluster_levels(
    prices: list[float], tolerance: float = 0.01, min_touches: int = 2
) -> list[Level]:
    """Group nearby pivot prices into levels, sorted from low to high.

    A zone starts at its lowest price and takes in every price up to
    ``tolerance`` (a fraction, so 0.01 is 1%) above that starting price.
    Measuring from the lowest price stops slowly rising prices from chaining
    into one huge zone. Zones with fewer than ``min_touches`` pivots are
    dropped, because a single turn may be a coincidence.
    """
    if tolerance <= 0:
        raise ValueError("Tolerance must be above 0.")
    if min_touches < 1:
        raise ValueError("Minimum touches must be at least 1.")

    zones: list[list[float]] = []
    for price in sorted(prices):
        if zones and price <= zones[-1][0] * (1 + tolerance):
            zones[-1].append(price)
        else:
            zones.append([price])

    return [
        Level(
            price=sum(zone) / len(zone),
            touches=len(zone),
            low=zone[0],
            high=zone[-1],
        )
        for zone in zones
        if len(zone) >= min_touches
    ]