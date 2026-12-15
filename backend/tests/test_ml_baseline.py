"""Tests for the logistic regression baseline model."""

from datetime import date, timedelta

import pytest

from app.analysis.ml_baseline import (
    BaselineResult,
    majority_class_accuracy,
    train_baseline,
)
from app.analysis.ml_features import FeatureRow

START = date(2024, 1, 1)


def make_rows(pairs: list[tuple[float, int]]) -> list[FeatureRow]:
    """One row per (feature value, label) pair, in time order."""
    return [
        FeatureRow(START + timedelta(days=index), [value], label)
        for index, (value, label) in enumerate(pairs)
    ]


def separable_rows(count: int) -> list[FeatureRow]:
    """Label is 1 exactly when the single feature is positive."""
    pairs = []
    for index in range(count):
        value = (index % 10) - 4.5
        pairs.append((value, 1 if value > 0 else 0))
    return make_rows(pairs)


def test_majority_class_accuracy_is_the_share_of_the_most_common_label():
    rows = make_rows([(0.0, 1), (0.0, 1), (0.0, 1), (0.0, 0)])

    assert majority_class_accuracy(rows) == pytest.approx(0.75)


def test_majority_class_accuracy_is_at_least_one_half():
    rows = make_rows([(0.0, 1), (0.0, 0), (0.0, 1), (0.0, 0)])

    assert majority_class_accuracy(rows) == pytest.approx(0.5)


def test_majority_class_accuracy_needs_rows():
    with pytest.raises(ValueError):
        majority_class_accuracy([])


def test_the_model_learns_a_clear_pattern():
    train = separable_rows(200)
    test = separable_rows(50)

    result = train_baseline(train, test)

    assert isinstance(result, BaselineResult)
    assert result.test_accuracy == pytest.approx(1.0)
    assert result.train_accuracy == pytest.approx(1.0)


def test_the_result_reports_the_baseline_and_the_row_counts():
    train = separable_rows(200)
    test = separable_rows(50)

    result = train_baseline(train, test)

    # Five of the ten feature values are positive, so both labels are equally common.
    assert result.majority_accuracy == pytest.approx(0.5)
    assert result.train_rows == 200
    assert result.test_rows == 50


def test_probabilities_are_between_zero_and_one_and_follow_the_pattern():
    train = separable_rows(200)
    test = separable_rows(50)

    result = train_baseline(train, test)
    high = result.model.predict_proba([[4.0]])[0][1]
    low = result.model.predict_proba([[-4.0]])[0][1]

    assert 0.0 <= low < 0.5 < high <= 1.0


def test_training_needs_both_classes():
    only_up = make_rows([(float(index), 1) for index in range(50)])

    with pytest.raises(ValueError):
        train_baseline(only_up, separable_rows(20))


def test_training_needs_test_rows():
    with pytest.raises(ValueError):
        train_baseline(separable_rows(100), [])


def test_unlabelled_rows_are_rejected():
    rows = separable_rows(50)
    rows.append(FeatureRow(START + timedelta(days=99), [1.0], None))

    with pytest.raises(ValueError):
        train_baseline(rows, separable_rows(20))