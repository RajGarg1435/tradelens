"""A machine-learning signal: the chance of a higher close, with an honest report.

The model is evaluated on newer data it never saw during training. The report
says whether it beat the trivial strategy of always guessing the most common
outcome. Most of the time on daily data it does not.
"""

from dataclasses import dataclass
from datetime import date

from app.analysis.ml_baseline import create_model, train_baseline
from app.analysis.ml_features import (
    DEFAULT_HORIZON,
    build_dataset,
    split_by_time,
)
from app.data.models import Candle

ML_DISCLAIMER = (
    "A probability estimated from past data. It is not a guarantee. "
    "For analysis only. Not investment advice."
)


@dataclass(frozen=True)
class MlSignal:
    """The probability of a higher close and how trustworthy the model is."""

    as_of: date
    model: str
    horizon_days: int
    probability_up: float
    test_accuracy: float
    majority_accuracy: float
    beats_baseline: bool
    train_rows: int
    test_rows: int


def build_ml_signal(
    candles: list[Candle],
    model_name: str = "logistic",
    horizon: int = DEFAULT_HORIZON,
) -> MlSignal:
    """Estimate the chance that the close ``horizon`` days ahead is higher.

    Accuracy is measured with a model trained on older rows only. The
    probability comes from the same model type trained on every labelled row.
    """
    rows = build_dataset(candles, horizon)
    train, test = split_by_time(rows, horizon=horizon)
    evaluation = train_baseline(train, test, model_name)

    latest = rows[-1]
    if latest.day != candles[-1].day:
        raise ValueError("Not enough history for the latest day.")

    labelled = [row for row in rows if row.label is not None]
    final_model = create_model(model_name)
    final_model.fit(
        [row.values for row in labelled],
        [row.label for row in labelled],
    )
    probability = float(final_model.predict_proba([latest.values])[0][1])

    return MlSignal(
        as_of=latest.day,
        model=model_name,
        horizon_days=horizon,
        probability_up=probability,
        test_accuracy=evaluation.test_accuracy,
        majority_accuracy=evaluation.majority_accuracy,
        beats_baseline=evaluation.test_accuracy > evaluation.majority_accuracy,
        train_rows=evaluation.train_rows,
        test_rows=evaluation.test_rows,
    )