"""Combine the rule-based components into one explainable signal."""

from dataclasses import dataclass

from app.analysis.indicator_rows import IndicatorRow
from app.analysis.pattern_scan import PatternMatch
from app.analysis.signal_rules import (
    SignalComponent,
    levels_component,
    macd_component,
    pattern_component,
    rsi_component,
    trend_component,
)
from app.analysis.support_resistance import SupportResistance

DEFAULT_THRESHOLD = 2


@dataclass(frozen=True)
class Signal:
    """The final signal with the votes behind it.

    ``score`` is the sum of the component votes and ``max_score`` is the
    highest score possible, which equals the number of components.
    """

    label: str
    score: int
    max_score: int
    components: list[SignalComponent]


def combine_components(
    components: list[SignalComponent], threshold: int = DEFAULT_THRESHOLD
) -> Signal:
    """Add up the votes and turn the total into BUY, HOLD or AVOID.

    A total of ``threshold`` or more is BUY, a total of ``-threshold`` or
    less is AVOID, and anything in between is HOLD. Requiring a margin keeps
    one noisy vote from deciding the signal.
    """
    if not components:
        raise ValueError("At least one component is required.")
    if threshold < 1:
        raise ValueError("Threshold must be at least 1.")

    score = sum(component.score for component in components)
    if score >= threshold:
        label = "BUY"
    elif score <= -threshold:
        label = "AVOID"
    else:
        label = "HOLD"

    return Signal(
        label=label,
        score=score,
        max_score=len(components),
        components=components,
    )


def build_signal(
    row: IndicatorRow,
    matches: list[PatternMatch],
    levels: SupportResistance,
    threshold: int = DEFAULT_THRESHOLD,
) -> Signal:
    """Build the signal for the day of ``row`` from all five components."""
    components = [
        trend_component(row),
        rsi_component(row),
        macd_component(row),
        pattern_component(matches, row.day),
        levels_component(levels, row.atr_14),
    ]
    return combine_components(components, threshold)