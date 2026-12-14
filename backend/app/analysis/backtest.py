"""Backtest: simulate long-only trades from a signal history.

Rules:
- A BUY signal at the close of a day is entered at the next day's open, when
  no position is open. Trading at the same close would use a price that was
  not available when the signal was known.
- The entry is skipped when the next open is more than ``max_gap_atr`` times
  the ATR above the signal day's close. The signal is stale after such a gap,
  and chasing it makes the stop-loss unrealistic.
- The stop-loss is ``atr_multiplier`` times the ATR below the entry and the
  target is ``reward_to_risk`` times that distance above it.
- A position is closed by the stop, the target, an AVOID signal (at the next
  open) or the end of the data (at the last close).
- If the stop and the target are both reached on one day, the stop is taken
  first. A gap through the stop or the target fills at the open.
- Charges of ``cost_rate`` apply to the value of every buy and every sell.
"""

from dataclasses import dataclass
from datetime import date
from math import floor

from app.analysis.signal_history import SignalPoint
from app.data.models import Candle


@dataclass(frozen=True)
class Trade:
    """One completed trade. ``pnl`` is the profit or loss after charges."""

    entry_day: date
    exit_day: date
    entry_price: float
    exit_price: float
    quantity: int
    exit_reason: str
    pnl: float


@dataclass(frozen=True)
class EquityPoint:
    """The value of the account at the close of one day."""

    day: date
    equity: float


@dataclass(frozen=True)
class BacktestResult:
    """Every trade and the day-by-day equity curve."""

    trades: list[Trade]
    equity_curve: list[EquityPoint]


@dataclass
class _Position:
    entry_day: date
    entry_price: float
    quantity: int
    stop: float
    target: float


def _open_position(
    candle: Candle,
    atr: float,
    cash: float,
    risk_percent: float,
    atr_multiplier: float,
    reward_to_risk: float,
    cost_rate: float,
) -> _Position | None:
    """Size and open a position at the candle's open, or None if too small."""
    entry = candle.open
    risk_per_unit = atr_multiplier * atr
    by_risk = floor(cash * risk_percent / 100 / risk_per_unit)
    by_cash = floor(cash / (entry * (1 + cost_rate)))
    quantity = min(by_risk, by_cash)
    if quantity < 1:
        return None
    return _Position(
        entry_day=candle.day,
        entry_price=entry,
        quantity=quantity,
        stop=entry - risk_per_unit,
        target=entry + reward_to_risk * risk_per_unit,
    )


def _intraday_exit(
    position: _Position, candle: Candle
) -> tuple[float | None, str]:
    """The exit price and reason during this candle, or (None, "")."""
    if candle.open <= position.stop:
        return candle.open, "stop"
    if candle.low <= position.stop:
        return position.stop, "stop"
    if candle.open >= position.target:
        return candle.open, "target"
    if candle.high >= position.target:
        return position.target, "target"
    return None, ""


def run_backtest(
    candles: list[Candle],
    history: list[SignalPoint],
    capital: float = 100_000.0,
    risk_percent: float = 1.0,
    atr_multiplier: float = 1.5,
    reward_to_risk: float = 2.0,
    cost_rate: float = 0.001,
    max_gap_atr: float = 1.0,
) -> BacktestResult:
    """Replay the signal history over the candles and record every trade."""
    if not candles:
        raise ValueError("At least one candle is required.")
    if len(candles) != len(history):
        raise ValueError("Candles and signal history must have the same length.")
    if capital <= 0:
        raise ValueError("Capital must be above 0.")
    if not 0 < risk_percent <= 100:
        raise ValueError("Risk percent must be above 0 and at most 100.")
    if atr_multiplier <= 0:
        raise ValueError("ATR multiplier must be above 0.")
    if reward_to_risk <= 0:
        raise ValueError("Reward to risk must be above 0.")
    if cost_rate < 0:
        raise ValueError("Cost rate cannot be negative.")
    if max_gap_atr < 0:
        raise ValueError("Maximum gap cannot be negative.")

    cash = capital
    position: _Position | None = None
    trades: list[Trade] = []
    equity_curve: list[EquityPoint] = []
    last_index = len(candles) - 1

    for index, candle in enumerate(candles):
        previous = history[index - 1] if index > 0 else None
        exit_price: float | None = None
        exit_reason = ""

        if position is not None:
            if previous is not None and previous.label == "AVOID":
                exit_price, exit_reason = candle.open, "signal"
        elif (
            previous is not None
            and previous.label == "BUY"
            and previous.atr is not None
            and previous.atr > 0
            and candle.open - previous.close <= max_gap_atr * previous.atr
        ):
            position = _open_position(
                candle,
                previous.atr,
                cash,
                risk_percent,
                atr_multiplier,
                reward_to_risk,
                cost_rate,
            )
            if position is not None:
                cash -= position.quantity * position.entry_price * (1 + cost_rate)

        if position is not None and exit_price is None:
            exit_price, exit_reason = _intraday_exit(position, candle)
        if position is not None and exit_price is None and index == last_index:
            exit_price, exit_reason = candle.close, "end"

        if position is not None and exit_price is not None:
            proceeds = position.quantity * exit_price * (1 - cost_rate)
            cost = position.quantity * position.entry_price * (1 + cost_rate)
            trades.append(
                Trade(
                    entry_day=position.entry_day,
                    exit_day=candle.day,
                    entry_price=position.entry_price,
                    exit_price=exit_price,
                    quantity=position.quantity,
                    exit_reason=exit_reason,
                    pnl=proceeds - cost,
                )
            )
            cash += proceeds
            position = None

        holdings = position.quantity * candle.close if position else 0.0
        equity_curve.append(EquityPoint(candle.day, cash + holdings))

    return BacktestResult(trades, equity_curve)