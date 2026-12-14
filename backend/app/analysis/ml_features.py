"""Features, labels and a time-based split for the machine-learning signal.

Every feature for a day uses only data up to that day, so a model never sees
the future. The label says whether the close ``horizon`` trading days later is
above the close of that day.
"""

from dataclasses import dataclass
from datetime import date

from app.analysis.indicator_rows import IndicatorRow, build_indicator_rows
from app.data.models import Candle

DEFAULT_HORIZON = 5
VOLUME_WINDOW = 20
LONGEST_RETURN = 10

FEATURE_NAMES = [
    "return_1",
    "return_5",
    "return_10",
    "rsi_14",
    "macd_histogram_pct",
    "distance_to_sma_50",
    "distance_to_sma_200",
    "atr_pct",
    "volume_ratio",
]


@dataclass(frozen=True)
class FeatureRow:
    """The features of one day and its label.

    ``label`` is 1 when the close ``horizon`` days later is higher, 0 when it
    is not, and None when that future close is not known yet.
    """

    day: date
    values: list[float]
    label: int | None


def _features(
    candles: list[Candle], row: IndicatorRow, index: int
) -> list[float] | None:
    """The feature values for one day, or None when history is too short."""
    if index < max(LONGEST_RETURN, VOLUME_WINDOW - 1):
        return None
    if (
        row.rsi_14 is None
        or row.macd_histogram is None
        or row.sma_50 is None
        or row.sma_200 is None
        or row.atr_14 is None
    ):
        return None

    recent_volumes = [
        candle.volume for candle in candles[index - VOLUME_WINDOW + 1 : index + 1]
    ]
    average_volume = sum(recent_volumes) / len(recent_volumes)
    if average_volume <= 0:
        return None

    close = row.close
    return [
        close / candles[index - 1].close - 1,
        close / candles[index - 5].close - 1,
        close / candles[index - 10].close - 1,
        row.rsi_14,
        row.macd_histogram / close,
        close / row.sma_50 - 1,
        close / row.sma_200 - 1,
        row.atr_14 / close,
        candles[index].volume / average_volume,
    ]


def build_dataset(
    candles: list[Candle], horizon: int = DEFAULT_HORIZON
) -> list[FeatureRow]:
    """Build one feature row per day that has enough history.

    The last ``horizon`` rows have no label because their future is unknown.
    They are still returned, so the newest day can be used for a prediction.
    """
    if horizon < 1:
        raise ValueError("Horizon must be at least 1.")

    indicator_rows = build_indicator_rows(candles)
    dataset: list[FeatureRow] = []
    for index, row in enumerate(indicator_rows):
        values = _features(candles, row, index)
        if values is None:
            continue
        label = None
        if index + horizon < len(candles):
            future_close = candles[index + horizon].close
            label = 1 if future_close > candles[index].close else 0
        dataset.append(FeatureRow(day=row.day, values=values, label=label))
    return dataset


def split_by_time(
    rows: list[FeatureRow],
    test_fraction: float = 0.2,
    horizon: int = DEFAULT_HORIZON,
) -> tuple[list[FeatureRow], list[FeatureRow]]:
    """Split labelled rows into older training rows and newer test rows.

    The split follows time and never shuffles. The last ``horizon`` training
    rows are dropped, because their labels look ``horizon`` days ahead into
    the period covered by the test rows.
    """
    if not 0 < test_fraction < 1:
        raise ValueError("Test fraction must be between 0 and 1.")
    if horizon < 1:
        raise ValueError("Horizon must be at least 1.")

    labelled = [row for row in rows if row.label is not None]
    cut = int(len(labelled) * (1 - test_fraction))
    train_end = cut - horizon
    if train_end < 1 or cut >= len(labelled):
        raise ValueError("Not enough labelled rows to split.")

    return labelled[:train_end], labelled[cut:]