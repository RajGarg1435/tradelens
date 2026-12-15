"""Tests for the model factory and the machine-learning signal."""

import math
from datetime import date, timedelta

import pytest

from app.analysis.ml_baseline import create_model, train_baseline
from app.analysis.ml_features import FeatureRow
from app.analysis.ml_signal import MlSignal, build_ml_signal
from app.data.models import Candle

START = date(2024, 1, 1)


def wavy_candles(length: int) -> list[Candle]:
    candles = []
    for index in range(length):
        close = round(100 + 0.3 * index + 5 * math.sin(index / 7), 2)
        candles.append(
            Candle(
                day=START + timedelta(days=index),
                open=close,
                high=close + 1,
                low=close - 1,
                close=close,
                volume=1000 + 10 * (index % 7),
            )
        )
    return candles


def separable_rows(count: int) -> list[FeatureRow]:
    """Label is 1 exactly when the single feature is positive."""
    rows = []
    for index in range(count):
        value = (index % 10) - 4.5
        rows.append(
            FeatureRow(
                START + timedelta(days=index), [value], 1 if value > 0 else 0
            )
        )
    return rows


@pytest.mark.parametrize("name", ["logistic", "xgboost"])
def test_create_model_builds_a_model_that_gives_probabilities(name):
    model = create_model(name)

    assert hasattr(model, "fit")
    assert hasattr(model, "predict_proba")


def test_create_model_rejects_an_unknown_name():
    with pytest.raises(ValueError):
        create_model("random_forest")


def test_xgboost_learns_a_clear_pattern():
    result = train_baseline(
        separable_rows(200), separable_rows(50), model_name="xgboost"
    )

    assert result.test_accuracy >= 0.95


def test_the_signal_reports_the_latest_day_and_a_valid_probability():
    candles = wavy_candles(700)

    signal = build_ml_signal(candles)

    assert isinstance(signal, MlSignal)
    assert signal.as_of == candles[-1].day
    assert signal.model == "logistic"
    assert signal.horizon_days == 5
    assert 0.0 <= signal.probability_up <= 1.0
    assert 0.0 <= signal.test_accuracy <= 1.0
    assert 0.5 <= signal.majority_accuracy <= 1.0
    assert signal.train_rows > 0
    assert signal.test_rows > 0


def test_beats_baseline_means_test_accuracy_is_above_the_majority_accuracy():
    signal = build_ml_signal(wavy_candles(700))

    assert signal.beats_baseline == (
        signal.test_accuracy > signal.majority_accuracy
    )


def test_the_signal_is_repeatable():
    candles = wavy_candles(700)

    first = build_ml_signal(candles, model_name="xgboost")
    second = build_ml_signal(candles, model_name="xgboost")

    assert first == second


def test_the_signal_works_with_xgboost():
    signal = build_ml_signal(wavy_candles(700), model_name="xgboost")

    assert signal.model == "xgboost"
    assert 0.0 <= signal.probability_up <= 1.0


def test_the_horizon_is_passed_through():
    signal = build_ml_signal(wavy_candles(700), horizon=3)

    assert signal.horizon_days == 3


def test_an_unknown_model_is_rejected():
    with pytest.raises(ValueError):
        build_ml_signal(wavy_candles(700), model_name="random_forest")


def test_a_short_history_is_rejected():
    with pytest.raises(ValueError):
        build_ml_signal(wavy_candles(100))