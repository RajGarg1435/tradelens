"""Tests for the candle data quality checks."""

from datetime import date

from app.data.models import Candle
from app.data.quality import check_candles, count_weekdays_between


def make_candle(day: date, close: float = 100.0) -> Candle:
    return Candle(
        day=day, open=close, high=close, low=close, close=close, volume=1000
    )


def week_of_candles() -> list[Candle]:
    """Monday 7 December to Friday 11 December 2026, one candle per day."""
    return [make_candle(date(2026, 12, day)) for day in range(7, 12)]


def codes(warnings) -> list[str]:
    return [warning.code for warning in warnings]


def test_weekdays_between_friday_and_monday_is_zero():
    assert count_weekdays_between(date(2026, 12, 11), date(2026, 12, 14)) == 0


def test_weekdays_between_monday_and_friday_is_three():
    assert count_weekdays_between(date(2026, 12, 7), date(2026, 12, 11)) == 3


def test_clean_series_has_no_warnings():
    assert check_candles(week_of_candles()) == []


def test_weekend_gap_is_not_reported():
    candles = [make_candle(date(2026, 12, 11)), make_candle(date(2026, 12, 14))]

    assert check_candles(candles) == []


def test_short_gap_for_a_holiday_is_tolerated():
    candles = [make_candle(date(2026, 12, 7)), make_candle(date(2026, 12, 11))]

    assert check_candles(candles) == []


def test_long_gap_is_reported():
    candles = [make_candle(date(2026, 12, 1)), make_candle(date(2026, 12, 9))]

    warnings = check_candles(candles)

    assert codes(warnings) == ["MISSING_DAYS"]
    assert "5 weekdays" in warnings[0].message


def test_duplicate_date_is_reported():
    candles = week_of_candles() + [make_candle(date(2026, 12, 9))]

    assert "DUPLICATE_DATE" in codes(check_candles(candles))


def test_large_rise_is_reported_with_percentage():
    candles = [
        make_candle(date(2026, 12, 7), close=100.0),
        make_candle(date(2026, 12, 8), close=125.0),
    ]

    warnings = check_candles(candles)

    assert codes(warnings) == ["LARGE_MOVE"]
    assert "+25.0%" in warnings[0].message


def test_large_fall_is_reported():
    candles = [
        make_candle(date(2026, 12, 7), close=100.0),
        make_candle(date(2026, 12, 8), close=75.0),
    ]

    warnings = check_candles(candles)

    assert codes(warnings) == ["LARGE_MOVE"]
    assert "-25.0%" in warnings[0].message


def test_normal_move_is_not_reported():
    candles = [
        make_candle(date(2026, 12, 7), close=100.0),
        make_candle(date(2026, 12, 8), close=105.0),
    ]

    assert check_candles(candles) == []


def test_unsorted_input_is_handled():
    candles = list(reversed(week_of_candles()))

    assert check_candles(candles) == []



def test_extreme_intraday_range_is_reported():
    wide = Candle(
        day=date(2026, 12, 8),
        open=44.3,
        high=50.2,
        low=44.05,
        close=44.33,
        volume=1000,
    )

    warnings = check_candles([wide])

    assert codes(warnings) == ["WIDE_RANGE"]
    assert warnings[0].day == date(2026, 12, 8)


def test_normal_intraday_range_is_not_reported():
    normal = Candle(
        day=date(2026, 12, 8),
        open=44.0,
        high=44.6,
        low=43.8,
        close=44.3,
        volume=1000,
    )

    assert check_candles([normal]) == []