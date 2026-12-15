"""Tests for the walk-forward evaluation of the machine-learning models."""

from datetime import date, timedelta

import pytest

from app.analysis.ml_features import FeatureRow
from app.analysis.ml_walk_forward import FoldResult, walk_forward

START = date(2024, 1, 1)


def pooled_rows(days: int, unlabelled_days: int = 0) -> list[FeatureRow]:
    """Two rows per day. The label is 1 exactly when the feature is positive."""
    rows = []
    for day_index in range(days + unlabelled_days):
        for offset in (0, 5):
            value = ((day_index + offset) % 10) - 4.5
            known = day_index < days
            rows.append(
                FeatureRow(
                    START + timedelta(days=day_index),
                    [value],
                    (1 if value > 0 else 0) if known else None,
                )
            )
    return rows


def test_walk_forward_makes_the_requested_folds_with_hand_counted_sizes():
    folds = walk_forward(pooled_rows(200))

    # 200 days: training starts with the first 100 days and each fold tests
    # the next 20 days. The first fold trains on days 0 to 95 (the last
    # 5 days are the embargo), with two rows per day.
    assert len(folds) == 5
    assert all(isinstance(fold, FoldResult) for fold in folds)
    assert folds[0].train_rows == 192
    assert all(fold.test_rows == 40 for fold in folds)
    assert folds[-1].train_rows == 2 * (180 - 5 + 1)


def test_a_clear_pattern_is_learned_in_every_fold():
    folds = walk_forward(pooled_rows(200))

    assert all(fold.model_accuracy == pytest.approx(1.0) for fold in folds)
    assert all(fold.majority_accuracy == pytest.approx(0.5) for fold in folds)


def test_folds_follow_time_without_overlap():
    folds = walk_forward(pooled_rows(200))

    assert folds[0].test_start == START + timedelta(days=100)
    assert folds[-1].test_end == START + timedelta(days=199)
    for earlier, later in zip(folds, folds[1:]):
        assert earlier.test_end < later.test_start


def test_unlabelled_rows_are_ignored():
    plain = walk_forward(pooled_rows(200))
    with_unlabelled = walk_forward(pooled_rows(200, unlabelled_days=5))

    assert plain == with_unlabelled


def test_the_number_of_folds_must_be_positive():
    with pytest.raises(ValueError):
        walk_forward(pooled_rows(200), folds=0)


@pytest.mark.parametrize("fraction", [0, 1])
def test_the_initial_fraction_must_be_between_zero_and_one(fraction):
    with pytest.raises(ValueError):
        walk_forward(pooled_rows(200), initial_fraction=fraction)


def test_the_horizon_must_be_positive():
    with pytest.raises(ValueError):
        walk_forward(pooled_rows(200), horizon=0)


def test_too_few_days_are_rejected():
    with pytest.raises(ValueError):
        walk_forward(pooled_rows(10))


def test_walk_forward_works_with_xgboost():
    folds = walk_forward(pooled_rows(200), model_name="xgboost")

    assert len(folds) == 5
    assert all(fold.model_accuracy >= 0.9 for fold in folds)


def test_training_needs_both_labels():
    rows = [
        FeatureRow(START + timedelta(days=index), [1.0], 1)
        for index in range(200)
    ]

    with pytest.raises(ValueError):
        walk_forward(rows) 