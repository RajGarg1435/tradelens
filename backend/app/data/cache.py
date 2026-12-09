"""SQLite cache for validated daily candles."""

import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterator
from zoneinfo import ZoneInfo

from app.data.manager import CandleResult
from app.data.models import Candle

IST = ZoneInfo("Asia/Kolkata")

SCHEMA = """
CREATE TABLE IF NOT EXISTS candles (
    symbol TEXT NOT NULL,
    day TEXT NOT NULL,
    open REAL NOT NULL,
    high REAL NOT NULL,
    low REAL NOT NULL,
    close REAL NOT NULL,
    volume INTEGER NOT NULL,
    PRIMARY KEY (symbol, day)
);
CREATE TABLE IF NOT EXISTS fetch_log (
    symbol TEXT PRIMARY KEY,
    fetched_at TEXT NOT NULL,
    source TEXT NOT NULL,
    years INTEGER NOT NULL
);
"""


class CandleCache:
    """Stores candles and remembers when and from where they were fetched."""

    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._session() as connection:
            connection.executescript(SCHEMA)

    @contextmanager
    def _session(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self._db_path)
        try:
            with connection:  # commits on success, rolls back on error
                yield connection
        finally:
            connection.close()

    def save(
        self,
        symbol: str,
        candles: list[Candle],
        source: str,
        years: int,
        now: datetime | None = None,
    ) -> None:
        """Replace the cached candles of a symbol with a fresh snapshot."""
        symbol = symbol.strip().upper()
        fetched_at = (now or datetime.now(IST)).isoformat()

        # One candle per symbol and date: keep the last one if a date repeats.
        unique = {candle.day: candle for candle in candles}
        rows = [
            (
                symbol,
                candle.day.isoformat(),
                candle.open,
                candle.high,
                candle.low,
                candle.close,
                candle.volume,
            )
            for candle in sorted(unique.values(), key=lambda item: item.day)
        ]

        with self._session() as connection:
            connection.execute("DELETE FROM candles WHERE symbol = ?", (symbol,))
            connection.executemany(
                "INSERT INTO candles VALUES (?, ?, ?, ?, ?, ?, ?)", rows
            )
            connection.execute(
                "INSERT OR REPLACE INTO fetch_log VALUES (?, ?, ?, ?)",
                (symbol, fetched_at, source, years),
            )

    def get_fresh(
        self,
        symbol: str,
        years: int,
        max_age: timedelta,
        now: datetime | None = None,
    ) -> CandleResult | None:
        """Return cached candles, or None if missing, too short or stale."""
        symbol = symbol.strip().upper()
        now = now or datetime.now(IST)

        with self._session() as connection:
            log = connection.execute(
                "SELECT fetched_at, source, years FROM fetch_log WHERE symbol = ?",
                (symbol,),
            ).fetchone()
            if log is None:
                return None

            fetched_at, source, cached_years = log
            too_short = cached_years < years
            too_old = now - datetime.fromisoformat(fetched_at) > max_age
            if too_short or too_old:
                return None

            # 366 days per year, so a leap year never cuts the first candle.
            cutoff = (now.date() - timedelta(days=366 * years)).isoformat()
            rows = connection.execute(
                "SELECT day, open, high, low, close, volume FROM candles "
                "WHERE symbol = ? AND day >= ? ORDER BY day",
                (symbol, cutoff),
            ).fetchall()

        if not rows:
            return None

        candles = [
            Candle(
                day=date.fromisoformat(day),
                open=open_,
                high=high,
                low=low,
                close=close,
                volume=volume,
            )
            for day, open_, high, low, close, volume in rows
        ]
        return CandleResult(candles=candles, source=source)