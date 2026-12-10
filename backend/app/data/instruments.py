"""NSE instrument list loading and search."""

import csv
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Instrument:
    """One tradable NSE instrument."""

    symbol: str
    name: str
    kind: str


def _read_rows(path: Path) -> list[dict[str, str]]:
    """Read a CSV file and remove stray spaces from headers and values."""
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as handle:
        reader = csv.DictReader(handle)
        return [
            {
                (key or "").strip(): (value or "").strip()
                for key, value in row.items()
            }
            for row in reader
        ]


def load_instruments(equity_path: Path, etf_path: Path) -> list[Instrument]:
    """Load NSE equities and ETFs into one list without duplicate symbols."""
    by_symbol: dict[str, Instrument] = {}

    for row in _read_rows(equity_path):
        symbol = row.get("SYMBOL", "").upper()
        name = row.get("NAME OF COMPANY", "")
        if symbol:
            by_symbol[symbol] = Instrument(symbol=symbol, name=name, kind="EQUITY")

    for row in _read_rows(etf_path):
        symbol = row.get("Symbol", "").upper()
        security = row.get("SecurityName", "")
        underlying = row.get("Underlying Asset", "")
        if symbol:
            name = f"{security} ({underlying})" if underlying else security
            by_symbol[symbol] = Instrument(symbol=symbol, name=name, kind="ETF")

    return sorted(by_symbol.values(), key=lambda instrument: instrument.symbol)


def _match_rank(instrument: Instrument, query: str) -> int | None:
    """Return how well an instrument matches (lower is better) or None."""
    symbol = instrument.symbol.upper()
    name = instrument.name.upper()

    if symbol == query:
        return 0
    if symbol.startswith(query):
        return 1
    if query in symbol:
        return 2
    if name.startswith(query):
        return 3
    if query in name:
        return 4
    return None


def search_instruments(
    instruments: list[Instrument], query: str, limit: int = 10
) -> list[Instrument]:
    """Find instruments by symbol or company name, best matches first."""
    query = query.strip().upper()
    if not query:
        return []

    ranked: list[tuple[int, str, Instrument]] = []
    for instrument in instruments:
        rank = _match_rank(instrument, query)
        if rank is not None:
            ranked.append((rank, instrument.symbol, instrument))

    ranked.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in ranked[:limit]]