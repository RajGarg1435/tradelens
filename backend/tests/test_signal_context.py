"""Tests for the pattern and support/resistance signal components."""

from datetime import date, timedelta

from app.analysis.pattern_scan import PatternMatch
from app.analysis.signal_rules import levels_component, pattern_component
from app.analysis.support_resistance import Level, SupportResistance

AS_OF = date(2024, 6, 7)


def match(pattern: str, bias: str, days_ago: int = 0) -> PatternMatch:
    return PatternMatch(AS_OF - timedelta(days=days_ago), pattern, bias, None)


def level(price: float) -> Level:
    return Level(price=price, touches=2, low=price, high=price)


def test_a_recent_bullish_pattern_is_bullish():
    component = pattern_component([match("hammer", "bullish")], AS_OF)

    assert component.name == "Patterns"
    assert component.score == 1
    assert "hammer" in component.reason


def test_a_recent_bearish_pattern_is_bearish():
    component = pattern_component(
        [match("bearish_engulfing", "bearish")], AS_OF
    )

    assert component.score == -1
    assert "bearish engulfing" in component.reason


def test_bullish_and_bearish_patterns_cancel_out():
    component = pattern_component(
        [match("hammer", "bullish"), match("bearish_engulfing", "bearish", 1)],
        AS_OF,
    )

    assert component.score == 0


def test_a_doji_alone_gives_no_vote():
    component = pattern_component([match("doji", "neutral")], AS_OF)

    assert component.score == 0


def test_no_patterns_gives_no_vote():
    component = pattern_component([], AS_OF)

    assert component.score == 0
    assert "No" in component.reason


def test_a_pattern_four_days_old_is_ignored():
    component = pattern_component([match("hammer", "bullish", 4)], AS_OF)

    assert component.score == 0


def test_a_pattern_three_days_old_still_counts():
    component = pattern_component([match("hammer", "bullish", 3)], AS_OF)

    assert component.score == 1


def test_price_near_support_is_bullish():
    levels = SupportResistance(100.0, [level(99.0)], [level(110.0)])

    component = levels_component(levels, atr=2.0)

    assert component.name == "Levels"
    assert component.score == 1
    assert "support" in component.reason


def test_price_near_resistance_is_bearish():
    levels = SupportResistance(100.0, [level(90.0)], [level(101.5)])

    component = levels_component(levels, atr=2.0)

    assert component.score == -1
    assert "resistance" in component.reason


def test_price_squeezed_between_two_near_levels_is_neutral():
    levels = SupportResistance(100.0, [level(99.0)], [level(101.0)])

    assert levels_component(levels, atr=2.0).score == 0


def test_price_far_from_both_levels_is_neutral():
    levels = SupportResistance(100.0, [level(90.0)], [level(110.0)])

    assert levels_component(levels, atr=2.0).score == 0


def test_a_distance_of_exactly_one_atr_counts_as_near():
    levels = SupportResistance(100.0, [level(98.0)], [])

    assert levels_component(levels, atr=2.0).score == 1


def test_levels_without_atr_give_no_vote():
    levels = SupportResistance(100.0, [level(99.0)], [])

    component = levels_component(levels, atr=None)

    assert component.score == 0
    assert "history" in component.reason


def test_no_levels_gives_no_vote():
    levels = SupportResistance(100.0, [], [])

    assert levels_component(levels, atr=2.0).score == 0