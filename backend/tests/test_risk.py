"""Tests for the risk calculator, checked against hand-calculated values."""

import pytest

from app.analysis.risk import calculate_risk_plan


def test_prototype_example_with_default_settings():
    # Risk amount = 100000 * 1% = 1000. Risk per share = 1.5 * 1.10 = 1.65.
    # Stop = 82.40 - 1.65 = 80.75. Quantity = floor(1000 / 1.65) = 606.
    # Target = 82.40 + 2 * 1.65 = 85.70. Capital needed = 606 * 82.40.
    plan = calculate_risk_plan(entry=82.40, atr=1.10, capital=100000)

    assert plan.stop_loss == 80.75
    assert plan.risk_per_unit == 1.65
    assert plan.risk_amount == 1000.0
    assert plan.quantity == 606
    assert plan.target == 85.70
    assert plan.capital_required == 49934.40
    assert plan.exceeds_capital is False


def test_custom_settings():
    # Risk amount = 50000 * 2% = 1000. Risk per share = 2.0 * 2 = 4.
    # Stop = 96. Quantity = 1000 / 4 = 250. Target = 100 + 3 * 4 = 112.
    plan = calculate_risk_plan(
        entry=100.0,
        atr=2.0,
        capital=50000,
        risk_percent=2.0,
        atr_multiplier=2.0,
        reward_to_risk=3.0,
    )

    assert plan.stop_loss == 96.0
    assert plan.quantity == 250
    assert plan.target == 112.0
    assert plan.capital_required == 25000.0


def test_quantity_is_rounded_down_so_risk_never_exceeds_the_limit():
    plan = calculate_risk_plan(entry=82.40, atr=1.10, capital=100000)

    assert plan.quantity * plan.risk_per_unit <= plan.risk_amount


def test_decimal_arithmetic_avoids_a_float_rounding_error():
    # Risk amount = 11000 * 1% = 110 and risk per share = 1.1, so exactly 100.
    # Plain float division gives 99.99999999999999 and would floor to 99.
    plan = calculate_risk_plan(
        entry=50.0, atr=1.1, capital=11000, risk_percent=1.0, atr_multiplier=1.0
    )

    assert plan.quantity == 100


def test_quantity_is_zero_when_one_share_risks_more_than_the_limit():
    # Risk amount = 10, but risk per share = 30.
    plan = calculate_risk_plan(entry=100.0, atr=20.0, capital=1000)

    assert plan.quantity == 0
    assert plan.stop_loss == 70.0
    assert plan.capital_required == 0.0
    assert plan.exceeds_capital is False


def test_flag_is_set_when_the_position_costs_more_than_the_capital():
    # Risk amount = 100 and risk per share = 0.1, so 1000 shares at 100 each.
    plan = calculate_risk_plan(
        entry=100.0, atr=0.1, capital=10000, atr_multiplier=1.0
    )

    assert plan.quantity == 1000
    assert plan.capital_required == 100000.0
    assert plan.exceeds_capital is True


VALID = {"entry": 100.0, "atr": 2.0, "capital": 50000}


@pytest.mark.parametrize(
    "override",
    [
        {"entry": 0},
        {"atr": 0},
        {"capital": 0},
        {"risk_percent": 0},
        {"risk_percent": 101},
        {"atr_multiplier": 0},
        {"reward_to_risk": 0},
        {"entry": 10.0, "atr": 10.0},  # stop-loss would fall below zero
    ],
)
def test_invalid_inputs_are_rejected(override):
    with pytest.raises(ValueError):
        calculate_risk_plan(**{**VALID, **override})