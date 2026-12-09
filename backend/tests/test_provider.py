"""Tests for the DataProvider contract."""

from datetime import date

import pytest

from app.data.models import Candle
from app.data.provider import DataProvider, DataProviderError


class FakeProvider(DataProvider):
    """In-memory provider used only for tests."""

    name = "fake"

    def get_daily_candles(self, symbol: str, years: int = 5) -> list[Candle]:
        if symbol != "GOLDBEES":
            raise DataProviderError(f"Unknown symbol: {symbol}")
        return [
            Candle(
                day=date(2026, 12, 1),
                open=82.0,
                high=83.0,
                low=81.5,
                close=82.4,
                volume=150000,
            )
        ]


class IncompleteProvider(DataProvider):
    """A provider that forgot to implement get_daily_candles."""

    name = "incomplete"


def test_base_class_cannot_be_used_directly():
    with pytest.raises(TypeError):
        DataProvider()


def test_provider_without_required_method_is_rejected():
    with pytest.raises(TypeError):
        IncompleteProvider()


def test_complete_provider_returns_candles():
    candles = FakeProvider().get_daily_candles("GOLDBEES")
    assert len(candles) == 1
    assert candles[0].close == 82.4


def test_provider_raises_error_for_unknown_symbol():
    with pytest.raises(DataProviderError):
        FakeProvider().get_daily_candles("UNKNOWN")