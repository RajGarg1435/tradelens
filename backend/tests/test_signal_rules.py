"""Tests for the rule-based signal components."""

from datetime import date

from app.analysis.indicator_rows import IndicatorRow
from app.analysis.signal_rules import (
    macd_component,
    rsi_component,
    trend_component,
)


def make_row(**overrides) -> IndicatorRow:
    """An indicator row with neutral defaults, overridden per test."""
    values = {
        "day": date(2024, 6, 3),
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


def test_trend_is_bullish_when_price_is_above_both_averages_in_order():
    component = trend_component(make_row(close=110, sma_50=105, sma_200=100))

    assert component.name == "Trend"
    assert component.score == 1
    assert "above" in component.reason


def test_trend_is_bearish_when_price_is_below_both_averages_in_order():
    component = trend_component(make_row(close=90, sma_50=95, sma_200=100))

    assert component.score == -1
    assert "below" in component.reason


def test_trend_is_neutral_when_the_averages_disagree():
    component = trend_component(make_row(close=102, sma_50=105, sma_200=100))

    assert component.score == 0


def test_trend_is_neutral_without_enough_history():
    component = trend_component(make_row(sma_200=None))

    assert component.score == 0
    assert "history" in component.reason


def test_rsi_below_30_is_bullish_because_the_stock_is_oversold():
    component = rsi_component(make_row(rsi_14=25.0))

    assert component.name == "RSI"
    assert component.score == 1
    assert "oversold" in component.reason


def test_rsi_above_70_is_bearish_because_the_stock_is_overbought():
    component = rsi_component(make_row(rsi_14=75.0))

    assert component.score == -1
    assert "overbought" in component.reason


def test_rsi_at_the_boundaries_is_neutral():
    assert rsi_component(make_row(rsi_14=30.0)).score == 0
    assert rsi_component(make_row(rsi_14=70.0)).score == 0


def test_rsi_is_neutral_without_enough_history():
    component = rsi_component(make_row(rsi_14=None))

    assert component.score == 0
    assert "history" in component.reason


def test_macd_positive_histogram_is_bullish():
    component = macd_component(make_row(macd_histogram=0.8))

    assert component.name == "MACD"
    assert component.score == 1


def test_macd_negative_histogram_is_bearish():
    component = macd_component(make_row(macd_histogram=-0.8))

    assert component.score == -1


def test_macd_zero_histogram_is_neutral():
    assert macd_component(make_row(macd_histogram=0.0)).score == 0


def test_macd_is_neutral_without_enough_history():
    component = macd_component(make_row(macd_histogram=None))

    assert component.score == 0
    assert "history" in component.reason