"""Tests for bullish and bearish engulfing detection."""

from datetime import date

from app.analysis.patterns import is_bearish_engulfing, is_bullish_engulfing
from app.data.models import Candle


def make_candle(open_: float, close: float) -> Candle:
    return Candle(
        day=date(2026, 1, 5),
        open=open_,
        high=max(open_, close) + 0.5,
        low=min(open_, close) - 0.5,
        close=close,
        volume=1000,
    )


def test_green_candle_covering_previous_red_body_is_bullish_engulfing():
    previous = make_candle(open_=102, close=100)
    current = make_candle(open_=99.5, close=103)

    assert is_bullish_engulfing(previous, current) is True


def test_bullish_engulfing_allows_open_equal_to_previous_close():
    previous = make_candle(open_=102, close=100)
    current = make_candle(open_=100, close=102.5)

    assert is_bullish_engulfing(previous, current) is True


def test_bullish_engulfing_needs_a_red_previous_candle():
    previous = make_candle(open_=100, close=102)
    current = make_candle(open_=101.5, close=104)

    assert is_bullish_engulfing(previous, current) is False


def test_bullish_engulfing_needs_a_green_current_candle():
    previous = make_candle(open_=102, close=100)
    current = make_candle(open_=103, close=99)

    assert is_bullish_engulfing(previous, current) is False


def test_bullish_engulfing_needs_the_body_to_be_fully_covered():
    previous = make_candle(open_=102, close=100)
    current = make_candle(open_=100.5, close=103)

    assert is_bullish_engulfing(previous, current) is False


def test_bullish_engulfing_needs_a_strictly_larger_body():
    previous = make_candle(open_=102, close=100)
    current = make_candle(open_=100, close=102)

    assert is_bullish_engulfing(previous, current) is False


def test_doji_as_previous_candle_is_never_engulfed():
    previous = make_candle(open_=100, close=100)
    current = make_candle(open_=99, close=103)

    assert is_bullish_engulfing(previous, current) is False
    assert is_bearish_engulfing(previous, current) is False


def test_red_candle_covering_previous_green_body_is_bearish_engulfing():
    previous = make_candle(open_=100, close=102)
    current = make_candle(open_=102.5, close=99)

    assert is_bearish_engulfing(previous, current) is True


def test_bearish_engulfing_needs_a_green_previous_candle():
    previous = make_candle(open_=102, close=100)
    current = make_candle(open_=102.5, close=99)

    assert is_bearish_engulfing(previous, current) is False


def test_bearish_engulfing_needs_a_red_current_candle():
    previous = make_candle(open_=100, close=102)
    current = make_candle(open_=99, close=104)

    assert is_bearish_engulfing(previous, current) is False


def test_bearish_engulfing_needs_the_body_to_be_fully_covered():
    previous = make_candle(open_=100, close=102)
    current = make_candle(open_=101.5, close=99)

    assert is_bearish_engulfing(previous, current) is False



def test_bullish_engulfing_ignores_a_previous_candle_that_is_nearly_a_doji():
    previous = make_candle(open_=100.0, close=99.98)
    current = make_candle(open_=99.9, close=101)

    assert is_bullish_engulfing(previous, current) is False


def test_bearish_engulfing_ignores_a_previous_candle_that_is_nearly_a_doji():
    # Based on GOLDBEES 2026-12-09 and 2026-12-10, where the previous body
    # was only 0.02.
    previous = make_candle(open_=105.55, close=105.57)
    current = make_candle(open_=105.67, close=105.45)

    assert is_bearish_engulfing(previous, current) is False


def test_engulfing_still_works_when_the_previous_body_is_clearly_visible():
    previous = make_candle(open_=102, close=101.5)
    current = make_candle(open_=101.4, close=102.2)

    assert is_bullish_engulfing(previous, current) is True