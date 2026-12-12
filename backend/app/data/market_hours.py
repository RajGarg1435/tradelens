"""Rules about when a trading day's candle is finished."""

from datetime import datetime, time

from app.data.cache import IST
from app.data.models import Candle

MARKET_CLOSE = time(15, 30)


def drop_incomplete_candle(
    candles: list[Candle], now: datetime | None = None
) -> list[Candle]:
    """Remove today's candle while the NSE session is still running.

    While the market is open, the latest candle's close is only the current
    price, so patterns and indicators built on it can change before the day
    ends. A candle from an earlier day, or from today after 15:30 IST, is
    final and is kept. ``now`` must be timezone-aware.
    """
    if now is None:
        now = datetime.now(IST)
    if now.tzinfo is None:
        raise ValueError("Current time must be timezone-aware.")

    local_now = now.astimezone(IST)
    if (
        candles
        and candles[-1].day == local_now.date()
        and local_now.time() < MARKET_CLOSE
    ):
        return candles[:-1]
    return list(candles)