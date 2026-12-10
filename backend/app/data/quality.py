"""Data quality checks for a series of daily candles."""

from dataclasses import dataclass
from datetime import date, timedelta

from app.data.models import Candle


@dataclass(frozen=True)
class QualityWarning:
    """One problem found in a series of candles."""

    code: str
    message: str
    day: date


def count_weekdays_between(start: date, end: date) -> int:
    """Count Monday to Friday dates strictly between two dates."""
    count = 0
    current = start + timedelta(days=1)
    while current < end:
        if current.weekday() < 5:
            count += 1
        current += timedelta(days=1)
    return count


def check_candles(
    candles: list[Candle],
    max_daily_move: float = 0.20,
    max_missing_weekdays: int = 3,
    max_intraday_range: float = 0.10,
) -> list[QualityWarning]:
    """Return warnings for extreme ranges, duplicate dates, gaps and moves.

    max_missing_weekdays tolerates normal market holidays until the NSE
    holiday calendar is added. max_intraday_range is the high-low spread as a
    share of the close; a very wide spread often means a bad price tick.
    """
    warnings: list[QualityWarning] = []
    ordered = sorted(candles, key=lambda candle: candle.day)

    for candle in ordered:
        spread = (candle.high - candle.low) / candle.close
        if spread > max_intraday_range:
            warnings.append(
                QualityWarning(
                    code="WIDE_RANGE",
                    message=(
                        f"High-low range is {spread:.1%} of the close on "
                        f"{candle.day.isoformat()}; one of the prices may be a bad tick."
                    ),
                    day=candle.day,
                )
            )

    for previous, current in zip(ordered, ordered[1:]):
        if current.day == previous.day:
            warnings.append(
                QualityWarning(
                    code="DUPLICATE_DATE",
                    message=f"More than one candle for {current.day.isoformat()}.",
                    day=current.day,
                )
            )
            continue

        missing = count_weekdays_between(previous.day, current.day)
        if missing > max_missing_weekdays:
            warnings.append(
                QualityWarning(
                    code="MISSING_DAYS",
                    message=(
                        f"{missing} weekdays have no candle between "
                        f"{previous.day.isoformat()} and {current.day.isoformat()}."
                    ),
                    day=current.day,
                )
            )

        move = current.close / previous.close - 1
        if abs(move) > max_daily_move:
            warnings.append(
                QualityWarning(
                    code="LARGE_MOVE",
                    message=(
                        f"Close changed by {move:+.1%} on {current.day.isoformat()}; "
                        "check for a split, bonus issue or bad data."
                    ),
                    day=current.day,
                )
            )

    return warnings