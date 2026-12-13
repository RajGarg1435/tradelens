"""Tests for combining signal components into a final signal."""

from datetime import date

import pytest

from app.analysis.indicator_rows import IndicatorRow
from app.analysis.pattern_scan import PatternMatch
from app.analysis.signal import build_signal, combine_components
from app.analysis.signal_rules import SignalComponent
from app.analysis.support_resistance import Level, SupportResistance

DAY = date(2024, 6, 7)


def votes(*scores: int) -> list[SignalComponent]:
    return [
        SignalComponent(f"Expert {index}", score, "reason")
        for index, score in enumerate(scores)
    ]


def make_row(**overrides) -> IndicatorRow:
    """An indicator row with neutral defaults, overridden per test."""
    values = {
        "day": DAY,
        "close": 100.0,
        "sma_50": 100.0,
        "sma_200": 100.0,
        "rsi_14": 50.0,
        "macd": 0.0,
        "macd_signal": 0.0,
        "macd_histogram": 0.0,
        "atr_14": 2.0,
    }
    values.update(overrides)
    return IndicatorRow(**values)


def level(price: float) -> Level:
    return Level(price=price, touches=2, low=price, high=price)


def test_a_total_at_the_threshold_is_buy():
    signal = combine_components(votes(1, 1, 0, 0, 0))

    assert signal.score == 2
    assert signal.label == "BUY"


def test_a_total_below_the_threshold_is_hold():
    signal = combine_components(votes(1, 0, 0, 0, 0))

    assert signal.score == 1
    assert signal.label == "HOLD"


def test_a_total_at_the_negative_threshold_is_avoid():
    signal = combine_components(votes(-1, -1, 0, 0, 0))

    assert signal.score == -2
    assert signal.label == "AVOID"


def test_opposing_votes_cancel_out_to_hold():
    signal = combine_components(votes(1, 1, -1, 0, 0))

    assert signal.score == 1
    assert signal.label == "HOLD"


def test_a_higher_threshold_needs_more_agreement():
    assert combine_components(votes(1, 1, 1, 0, 0), threshold=3).label == "BUY"
    assert combine_components(votes(1, 1, 0, 0, 0), threshold=3).label == "HOLD"


def test_at_least_one_component_is_required():
    with pytest.raises(ValueError):
        combine_components([])


def test_threshold_must_be_at_least_one():
    with pytest.raises(ValueError):
        combine_components(votes(1, 1), threshold=0)


def test_the_signal_keeps_every_component_and_the_maximum_score():
    components = votes(1, 0, -1, 0, 1)

    signal = combine_components(components)

    assert signal.components == components
    assert signal.max_score == 5


def test_all_bullish_experts_give_a_buy_with_the_full_score():
    row = make_row(
        close=110, sma_50=105, sma_200=100, rsi_14=25.0, macd_histogram=0.5
    )
    matches = [PatternMatch(DAY, "hammer", "bullish", "down")]
    levels = SupportResistance(110.0, [level(109.0)], [level(130.0)])

    signal = build_signal(row, matches, levels)

    assert signal.label == "BUY"
    assert signal.score == 5
    assert signal.max_score == 5


def test_all_bearish_experts_give_an_avoid_with_the_lowest_score():
    row = make_row(
        close=90, sma_50=95, sma_200=100, rsi_14=75.0, macd_histogram=-0.5
    )
    matches = [PatternMatch(DAY, "bearish_engulfing", "bearish", "up")]
    levels = SupportResistance(90.0, [level(70.0)], [level(91.0)])

    signal = build_signal(row, matches, levels)

    assert signal.label == "AVOID"
    assert signal.score == -5


def test_a_quiet_market_gives_hold_and_lists_the_experts_in_order():
    levels = SupportResistance(100.0, [], [])

    signal = build_signal(make_row(), [], levels)

    assert signal.label == "HOLD"
    assert signal.score == 0
    assert [component.name for component in signal.components] == [
        "Trend",
        "RSI",
        "MACD",
        "Patterns",
        "Levels",
    ]