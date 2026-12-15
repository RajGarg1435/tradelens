"""A logistic regression baseline for the machine-learning signal.

The model is deliberately simple. Its test accuracy is compared with the
accuracy of always guessing the most common label, so it is clear whether the
model learned anything beyond that.
"""

from dataclasses import dataclass

from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.analysis.ml_features import FeatureRow


@dataclass(frozen=True)
class BaselineResult:
    """A trained model and how it performed on older and newer data."""

    model: Pipeline
    train_accuracy: float
    test_accuracy: float
    majority_accuracy: float
    train_rows: int
    test_rows: int


def majority_class_accuracy(rows: list[FeatureRow]) -> float:
    """Accuracy of always predicting the most common label."""
    if not rows:
        raise ValueError("At least one row is required.")
    ups = sum(1 for row in rows if row.label == 1)
    return max(ups, len(rows) - ups) / len(rows)


def _split_xy(rows: list[FeatureRow]) -> tuple[list[list[float]], list[int]]:
    if any(row.label is None for row in rows):
        raise ValueError("All rows must have a label.")
    return [row.values for row in rows], [int(row.label) for row in rows]


def train_baseline(
    train_rows: list[FeatureRow], test_rows: list[FeatureRow]
) -> BaselineResult:
    """Train on older rows and measure accuracy on newer rows.

    The majority-class accuracy is measured on the test rows, because that is
    the number the model has to beat.
    """
    if not test_rows:
        raise ValueError("At least one test row is required.")

    train_x, train_y = _split_xy(train_rows)
    test_x, test_y = _split_xy(test_rows)
    if len(set(train_y)) < 2:
        raise ValueError("Training rows need both labels.")

    model = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=1000)),
        ]
    )
    model.fit(train_x, train_y)

    return BaselineResult(
        model=model,
        train_accuracy=float(model.score(train_x, train_y)),
        test_accuracy=float(model.score(test_x, test_y)),
        majority_accuracy=majority_class_accuracy(test_rows),
        train_rows=len(train_rows),
        test_rows=len(test_rows),
    )