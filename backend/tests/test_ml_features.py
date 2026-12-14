"""Tests for the machine-learning features, labels and time-based split."""

import math
from datetime import date, timedelta

import pytest

from app.analysis.ml_features import (
    FEATURE_NAMES,
    FeatureRow,
    build_dataset,
    split_by_time,
)
from app.data.models import Candle

START = date(2024, 1, 1)


def build_candles(
    closes: list[float], volumes: list[float] | None = None
) -> list[Candle]:
    """One candle per close with a range of 2 around it."""
    return [
        Candle(
            day=START + timedelta(days=index),
            open=close,
            high=close + 1,
            low=close - 1,
            close=close,
            volume=volumes[index] if volumes else 1000,
        )
        for index, close in enumerate(closes)
    ]


# A steady rise of 1 per day: close on day i is 100 + i.
RISING = build_candles([100 + index for index in range(300)])

# A steady fall of 1 per day: close on day i is 400 - i.
FALLING = build_candles([400 - index for index in range(300)])


def wavy_candles(length: int) -> list[Candle]:
    closes = [
        round(100 + 0.3 * index + 5 * math.sin(index / 7), 2)
        for index in range(length)
    ]
    volumes = [1000 + 10 * (index % 7) for index in range(length)]
    return build_candles(closes, volumes)


def by_day(rows: list[FeatureRow]) -> dict[date, FeatureRow]:
    return {row.day: row for row in rows}


def make_rows(labelled: int, unlabelled: int = 0) -> list[FeatureRow]:
    rows = []
    for index in range(labelled + unlabelled):
        label = index % 2 if index < labelled else None
        rows.append(
            FeatureRow(START + timedelta(days=index), [float(index)], label)
        )
    return rows


def test_every_row_has_one_value_per_feature_name():
    rows = build_dataset(RISING)

    assert len(FEATURE_NAMES) == 9
    assert all(len(row.values) == len(FEATURE_NAMES) for row in rows)


def test_rows_start_once_every_indicator_has_a_value():
    rows = build_dataset(RISING)

    # The 200-day average first exists on day 199, so 300 candles give 101 rows.
    assert len(rows) == 101
    assert rows[0].day == START + timedelta(days=199)
    assert rows[-1].day == START + timedelta(days=299)


def test_features_match_hand_calculated_values():
    row = by_day(build_dataset(RISING))[START + timedelta(days=250)]

    # Close is 350. The 50-day average is 325.5 and the 200-day average is
    # 250.5. Every true range is 2, so ATR is 2. RSI is 100 because the price
    # only rises, the MACD histogram has settled at 0, and volume is constant.
    expected = [
        1 / 349,
        5 / 345,
        10 / 340,
        100.0,
        0.0,
        24.5 / 325.5,
        99.5 / 250.5,
        2 / 350,
        1.0,
    ]
    assert row.values == pytest.approx(expected, rel=1e-6, abs=1e-6)


def test_a_rising_series_is_labelled_up():
    labelled = [row for row in build_dataset(RISING) if row.label is not None]

    assert labelled
    assert all(row.label == 1 for row in labelled)


def test_a_falling_series_is_labelled_down():
    labelled = [row for row in build_dataset(FALLING) if row.label is not None]

    assert labelled
    assert all(row.label == 0 for row in labelled)


def test_the_last_rows_have_no_label_because_the_future_is_unknown():
    rows = build_dataset(RISING)

    assert [row.label for row in rows[-5:]] == [None] * 5
    assert all(row.label is not None for row in rows[:-5])


def test_a_shorter_horizon_leaves_fewer_rows_unlabelled():
    rows = build_dataset(RISING, horizon=1)

    assert rows[-1].label is None
    assert all(row.label is not None for row in rows[:-1])


def test_features_never_use_later_candles():
    candles = wavy_candles(300)

    short_rows = build_dataset(candles[:250])
    full_by_day = by_day(build_dataset(candles))

    assert short_rows
    for row in short_rows:
        later = full_by_day[row.day]
        assert row.values == pytest.approx(later.values)
        if row.label is not None:
            assert row.label == later.label


def test_a_short_history_gives_no_rows():
    assert build_dataset(RISING[:100]) == []


def test_the_horizon_must_be_positive():
    with pytest.raises(ValueError):
        build_dataset(RISING, horizon=0)


def test_the_split_keeps_time_order_with_a_gap_between_train_and_test():
    train, test = split_by_time(make_rows(100), test_fraction=0.2, horizon=5)

    assert len(train) == 75
    assert len(test) == 20
    assert train[-1].day == START + timedelta(days=74)
    assert test[0].day == START + timedelta(days=80)
    assert test[-1].day == START + timedelta(days=99)


def test_the_split_never_uses_unlabelled_rows():
    train, test = split_by_time(make_rows(100, unlabelled=5))

    assert len(train) == 75
    assert len(test) == 20
    assert all(row.label is not None for row in train + test)


@pytest.mark.parametrize("fraction", [0, 1, 1.5])
def test_the_test_fraction_must_be_between_zero_and_one(fraction):
    with pytest.raises(ValueError):
        split_by_time(make_rows(100), test_fraction=fraction)


def test_the_split_needs_enough_labelled_rows():
    with pytest.raises(ValueError):
        split_by_time(make_rows(5), test_fraction=0.2, horizon=5)