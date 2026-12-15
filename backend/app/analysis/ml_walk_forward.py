"""Walk-forward evaluation of the machine-learning models.

A single train and test split can be lucky or unlucky. Walk-forward testing
repeats it: each fold trains on everything before a test period and is scored
on that period, then the window moves forward in time. Rows from several
instruments can be pooled, and the cut-offs are always calendar days, so no
fold ever trains on days that fall inside its test period.
"""

from dataclasses import dataclass
from datetime import date

from app.analysis.ml_baseline import create_model, majority_class_accuracy
from app.analysis.ml_features import DEFAULT_HORIZON, FeatureRow


@dataclass(frozen=True)
class FoldResult:
    """The score of one model on one test period."""

    test_start: date
    test_end: date
    train_rows: int
    test_rows: int
    majority_accuracy: float
    model_accuracy: float


def walk_forward(
    rows: list[FeatureRow],
    model_name: str = "logistic",
    folds: int = 5,
    initial_fraction: float = 0.5,
    horizon: int = DEFAULT_HORIZON,
) -> list[FoldResult]:
    """Score a model on ``folds`` consecutive test periods.

    The first ``initial_fraction`` of the days is the smallest training set.
    The remaining days are divided into equal test periods. The last
    ``horizon`` days before each test period are left out of training, because
    their labels look ahead into the test period.
    """
    if folds < 1:
        raise ValueError("Folds must be at least 1.")
    if not 0 < initial_fraction < 1:
        raise ValueError("Initial fraction must be between 0 and 1.")
    if horizon < 1:
        raise ValueError("Horizon must be at least 1.")

    labelled = [row for row in rows if row.label is not None]
    days = sorted({row.day for row in labelled})
    start = int(len(days) * initial_fraction)
    step = int(len(days) * (1 - initial_fraction) / folds)
    if step < 1 or start - horizon < 1:
        raise ValueError("Not enough days for a walk-forward test.")

    results: list[FoldResult] = []
    for fold in range(folds):
        first = start + fold * step
        last = len(days) if fold == folds - 1 else first + step
        train_last_day = days[first - horizon]
        test_first_day = days[first]
        test_last_day = days[last - 1]

        train = [row for row in labelled if row.day <= train_last_day]
        test = [
            row
            for row in labelled
            if test_first_day <= row.day <= test_last_day
        ]
        train_y = [int(row.label) for row in train]
        if len(set(train_y)) < 2:
            raise ValueError("Training rows need both labels.")

        model = create_model(model_name)
        model.fit([row.values for row in train], train_y)
        accuracy = model.score(
            [row.values for row in test], [int(row.label) for row in test]
        )
        results.append(
            FoldResult(
                test_start=test_first_day,
                test_end=test_last_day,
                train_rows=len(train),
                test_rows=len(test),
                majority_accuracy=majority_class_accuracy(test),
                model_accuracy=float(accuracy),
            )
        )
    return results