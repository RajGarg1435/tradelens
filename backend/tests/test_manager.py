"""Tests for the DataManager fallback behaviour."""

from datetime import date

import pytest

from app.data.manager import DataManager
from app.data.models import Candle
from app.data.provider import DataProvider, DataProviderError


def sample_candle() -> Candle:
    return Candle(
        day=date(2026, 12, 1),
        open=82.0,
        high=83.0,
        low=81.5,
        close=82.4,
        volume=150000,
    )


class WorkingProvider(DataProvider):
    """Always returns one candle and records how often it was called."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.calls = 0

    def get_daily_candles(self, symbol: str, years: int = 5) -> list[Candle]:
        self.calls += 1
        return [sample_candle()]


class FailingProvider(DataProvider):
    """Always fails with a DataProviderError."""

    def __init__(self, name: str) -> None:
        self.name = name

    def get_daily_candles(self, symbol: str, years: int = 5) -> list[Candle]:
        raise DataProviderError("service unavailable")


def test_primary_provider_is_used_when_it_works():
    primary = WorkingProvider("primary")
    backup = WorkingProvider("backup")

    result = DataManager([primary, backup]).get_daily_candles("GOLDBEES")

    assert result.source == "primary"
    assert len(result.candles) == 1
    assert backup.calls == 0


def test_fallback_is_used_when_primary_fails():
    backup = WorkingProvider("backup")

    result = DataManager([FailingProvider("primary"), backup]).get_daily_candles(
        "GOLDBEES"
    )

    assert result.source == "backup"
    assert backup.calls == 1


def test_error_is_raised_when_all_providers_fail():
    manager = DataManager([FailingProvider("one"), FailingProvider("two")])

    with pytest.raises(DataProviderError) as info:
        manager.get_daily_candles("GOLDBEES")

    assert "one" in str(info.value)
    assert "two" in str(info.value)


def test_manager_requires_at_least_one_provider():
    with pytest.raises(ValueError):
        DataManager([])