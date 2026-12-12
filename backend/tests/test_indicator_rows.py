"""Tests for combining all indicators into one row per trading day."""

from datetime import date, timedelta

import pytest

from app.analysis.indicator_rows import build_indicator_rows
from app.analysis.indicators import atr, macd, rsi, sma
from app.data.models import Candle


def make_candles(count: int) -> list[Candle]:
    start = date(2024, 1, 1)
    candles = []
    for index in range(count):
        close = 100 + index + (index % 3)
        candles.append(
            Candle(
                day=start + timedelta(days=index),
                open=close,
                high=close + 1,
                low=close - 1,
                close=close,
                volume=1000,
            )
        )
    return candles


def test_returns_one_row_per_candle_with_matching_day_and_close():
    candles = make_candles(30)

    rows = build_indicator_rows(candles)

    assert len(rows) == len(candles)
    assert [row.day for row in rows] == [candle.day for candle in candles]
    assert [row.close for row in rows] == [candle.close for candle in candles]


def test_empty_input_returns_empty_list():
    assert build_indicator_rows([]) == []


def test_sma_values_appear_only_when_enough_history_exists():
    rows = build_indicator_rows(make_candles(210))

    assert rows[48].sma_50 is None
    assert rows[49].sma_50 is not None
    assert rows[198].sma_200 is None
    assert rows[199].sma_200 is not None


def test_rsi_atr_and_macd_start_at_expected_positions():
    rows = build_indicator_rows(make_candles(60))

    assert rows[13].rsi_14 is None
    assert rows[14].rsi_14 is not None
    assert rows[12].atr_14 is None
    assert rows[13].atr_14 is not None
    assert rows[24].macd is None
    assert rows[25].macd is not None
    assert rows[32].macd_signal is None
    assert rows[33].macd_signal is not None
    assert rows[32].macd_histogram is None
    assert rows[33].macd_histogram is not None


def test_last_row_matches_direct_indicator_calls():
    candles = make_candles(250)
    closes = [candle.close for candle in candles]
    highs = [candle.high for candle in candles]
    lows = [candle.low for candle in candles]

    last = build_indicator_rows(candles)[-1]
    macd_result = macd(closes)

    assert last.sma_50 == pytest.approx(sma(closes, 50)[-1])
    assert last.sma_200 == pytest.approx(sma(closes, 200)[-1])
    assert last.rsi_14 == pytest.approx(rsi(closes, 14)[-1])
    assert last.atr_14 == pytest.approx(atr(highs, lows, closes, 14)[-1])
    assert last.macd == pytest.approx(macd_result.macd[-1])
    assert last.macd_signal == pytest.approx(macd_result.signal[-1])
    assert last.macd_histogram == pytest.approx(macd_result.histogram[-1])