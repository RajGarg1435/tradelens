"""Performance metrics for a backtest and the buy-and-hold benchmark."""

from dataclasses import dataclass
from math import sqrt
from statistics import mean, stdev

from app.analysis.backtest import EquityPoint, Trade
from app.data.models import Candle

TRADING_DAYS_PER_YEAR = 252
CALENDAR_DAYS_PER_YEAR = 365.25


@dataclass(frozen=True)
class Metrics:
    """Summary of one equity curve.

    ``total_return``, ``annual_return`` and ``max_drawdown`` are fractions,
    so 0.1 means 10%. ``max_drawdown`` is zero or negative. ``sharpe_ratio``
    and ``win_rate`` are None when they cannot be calculated.
    """

    total_return: float
    annual_return: float
    max_drawdown: float
    sharpe_ratio: float | None
    win_rate: float | None
    trades: int


def compute_metrics(
    equity_curve: list[EquityPoint], trades: list[Trade]
) -> Metrics:
    """Calculate return, drawdown, Sharpe ratio and win rate.

    The Sharpe ratio uses daily returns of the equity curve, the sample
    standard deviation and a risk-free rate of zero, scaled by the square
    root of 252 trading days.
    """
    if not equity_curve:
        raise ValueError("The equity curve must have at least one point.")

    first, last = equity_curve[0], equity_curve[-1]
    if first.equity <= 0:
        raise ValueError("The starting equity must be above 0.")

    total_return = last.equity / first.equity - 1

    days = (last.day - first.day).days
    if days <= 0:
        annual_return = 0.0
    elif last.equity <= 0:
        annual_return = -1.0
    else:
        annual_return = (last.equity / first.equity) ** (
            CALENDAR_DAYS_PER_YEAR / days
        ) - 1

    peak = first.equity
    max_drawdown = 0.0
    for point in equity_curve:
        peak = max(peak, point.equity)
        max_drawdown = min(max_drawdown, (point.equity - peak) / peak)

    daily_returns = [
        current.equity / previous.equity - 1
        for previous, current in zip(equity_curve, equity_curve[1:])
        if previous.equity > 0
    ]
    sharpe_ratio = None
    if len(daily_returns) >= 2:
        deviation = stdev(daily_returns)
        if deviation > 0:
            sharpe_ratio = (
                mean(daily_returns) / deviation * sqrt(TRADING_DAYS_PER_YEAR)
            )

    win_rate = None
    if trades:
        win_rate = sum(1 for trade in trades if trade.pnl > 0) / len(trades)

    return Metrics(
        total_return=total_return,
        annual_return=annual_return,
        max_drawdown=max_drawdown,
        sharpe_ratio=sharpe_ratio,
        win_rate=win_rate,
        trades=len(trades),
    )


def buy_and_hold_curve(
    candles: list[Candle], capital: float, cost_rate: float
) -> list[EquityPoint]:
    """Equity of buying at the first close and holding to the last close.

    The same charge rate as the strategy is paid when buying and, on the
    last day, when selling, so the comparison is fair. Fractional shares
    are allowed.
    """
    if not candles:
        raise ValueError("At least one candle is required.")
    if capital <= 0:
        raise ValueError("Capital must be above 0.")
    if cost_rate < 0:
        raise ValueError("Cost rate cannot be negative.")

    shares = capital / (candles[0].close * (1 + cost_rate))
    curve = [
        EquityPoint(candle.day, shares * candle.close) for candle in candles
    ]
    last = curve[-1]
    curve[-1] = EquityPoint(last.day, last.equity * (1 - cost_rate))
    return curve