"""Risk calculator: stop-loss, target and position size from ATR."""

from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

TWO_PLACES = Decimal("0.01")


@dataclass(frozen=True)
class RiskPlan:
    """The result of one risk calculation. Money values are in rupees."""

    entry: float
    atr: float
    atr_multiplier: float
    stop_loss: float
    risk_per_unit: float
    risk_amount: float
    quantity: int
    target: float
    reward_to_risk: float
    capital_required: float
    exceeds_capital: bool


def _decimal(value: float) -> Decimal:
    """Convert through text so 1.1 stays exactly 1.1."""
    return Decimal(str(value))


def _money(value: Decimal) -> float:
    return float(value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP))


def calculate_risk_plan(
    entry: float,
    atr: float,
    capital: float,
    risk_percent: float = 1.0,
    atr_multiplier: float = 1.5,
    reward_to_risk: float = 2.0,
) -> RiskPlan:
    """Calculate stop-loss, position size and target for a long trade.

    stop_loss = entry - atr_multiplier * atr
    quantity  = floor((capital * risk_percent / 100) / (entry - stop_loss))
    target    = entry + reward_to_risk * (entry - stop_loss)
    """
    if entry <= 0:
        raise ValueError("Entry price must be positive.")
    if atr <= 0:
        raise ValueError("ATR must be positive.")
    if capital <= 0:
        raise ValueError("Capital must be positive.")
    if not 0 < risk_percent <= 100:
        raise ValueError("Risk percent must be above 0 and at most 100.")
    if atr_multiplier <= 0:
        raise ValueError("ATR multiplier must be positive.")
    if reward_to_risk <= 0:
        raise ValueError("Reward to risk must be positive.")

    entry_d = _decimal(entry)
    capital_d = _decimal(capital)

    risk_per_unit = _decimal(atr) * _decimal(atr_multiplier)
    stop_loss = entry_d - risk_per_unit
    if stop_loss <= 0:
        raise ValueError("The stop-loss would fall to zero or below.")

    risk_amount = capital_d * _decimal(risk_percent) / Decimal(100)
    quantity = int((risk_amount / risk_per_unit).to_integral_value(ROUND_DOWN))
    target = entry_d + risk_per_unit * _decimal(reward_to_risk)
    capital_required = entry_d * quantity

    return RiskPlan(
        entry=_money(entry_d),
        atr=_money(_decimal(atr)),
        atr_multiplier=atr_multiplier,
        stop_loss=_money(stop_loss),
        risk_per_unit=_money(risk_per_unit),
        risk_amount=_money(risk_amount),
        quantity=quantity,
        target=_money(target),
        reward_to_risk=reward_to_risk,
        capital_required=_money(capital_required),
        exceeds_capital=capital_required > capital_d,
    )