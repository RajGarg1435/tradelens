"""Tests for grouping pivot prices into support and resistance levels."""

import pytest

from app.analysis.support_resistance import cluster_levels

PRICES = [100, 100.5, 100.9, 110, 110.4, 120]


def test_nearby_prices_form_one_level_with_touch_count():
    levels = cluster_levels(PRICES, tolerance=0.01, min_touches=2)

    assert len(levels) == 2

    assert levels[0].price == pytest.approx(100.4666667)
    assert levels[0].touches == 3
    assert levels[0].low == 100
    assert levels[0].high == 100.9

    assert levels[1].price == pytest.approx(110.2)
    assert levels[1].touches == 2
    assert levels[1].low == 110
    assert levels[1].high == 110.4


def test_levels_with_too_few_touches_are_dropped():
    levels = cluster_levels(PRICES, tolerance=0.01, min_touches=2)

    assert all(level.touches >= 2 for level in levels)
    assert 120 not in [level.price for level in levels]


def test_a_single_touch_is_kept_when_allowed():
    levels = cluster_levels(PRICES, tolerance=0.01, min_touches=1)

    assert len(levels) == 3
    assert levels[2].price == 120
    assert levels[2].touches == 1


def test_a_zone_is_measured_from_its_lowest_price_so_it_does_not_chain():
    levels = cluster_levels(
        [100, 100.9, 101.8, 102.7], tolerance=0.01, min_touches=2
    )

    assert len(levels) == 2
    assert levels[0].price == pytest.approx(100.45)
    assert levels[1].price == pytest.approx(102.25)


def test_input_order_does_not_matter():
    shuffled = [110.4, 100.5, 120, 100, 110, 100.9]

    assert cluster_levels(shuffled) == cluster_levels(PRICES)


def test_no_prices_means_no_levels():
    assert cluster_levels([]) == []


def test_invalid_settings_are_rejected():
    with pytest.raises(ValueError):
        cluster_levels(PRICES, tolerance=0)
    with pytest.raises(ValueError):
        cluster_levels(PRICES, min_touches=0)