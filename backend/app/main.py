"""TradeLens backend entry point."""

from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from app.data.cache import CandleCache
from app.data.instruments import load_instruments, search_instruments
from app.data.manager import DataManager
from app.data.models import Candle
from app.data.provider import DataProviderError
from app.data.quality import check_candles
from app.data.service import CandleService
from app.data.yfinance_provider import YFinanceProvider

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BACKEND_DIR / "data" / "tradelens.db"
RESOURCES_DIR = BACKEND_DIR / "resources"

app = FastAPI(
    title="TradeLens API",
    description="Backend service for the TradeLens stock analysis application.",
    version="0.1.0",
)

candle_service = CandleService(
    manager=DataManager([YFinanceProvider()]),
    cache=CandleCache(DATABASE_PATH),
)

instruments = load_instruments(
    equity_path=RESOURCES_DIR / "EQUITY_L.csv",
    etf_path=RESOURCES_DIR / "eq_etfseclist.csv",
)


class QualityWarningResponse(BaseModel):
    """A data quality problem found in the returned candles."""

    code: str
    message: str
    day: date


class CandlesResponse(BaseModel):
    """Daily candles for one instrument, with source and quality warnings."""

    symbol: str
    source: str
    count: int
    warnings: list[QualityWarningResponse]
    candles: list[Candle]


class InstrumentResponse(BaseModel):
    """One search result."""

    symbol: str
    name: str
    kind: str


@app.get("/health")
def health_check() -> dict[str, str]:
    """Report that the service is running."""
    return {"status": "ok"}


@app.get("/search", response_model=list[InstrumentResponse])
def search(
    q: str = Query(min_length=1, max_length=50),
    limit: int = Query(default=10, ge=1, le=50),
) -> list[InstrumentResponse]:
    """Suggest NSE equities and ETFs by symbol or company name."""
    return [
        InstrumentResponse(
            symbol=item.symbol, name=item.name, kind=item.kind
        )
        for item in search_instruments(instruments, q, limit)
    ]


@app.get("/candles/{symbol}", response_model=CandlesResponse)
def get_candles(
    symbol: str, years: int = Query(default=5, ge=1, le=10)
) -> CandlesResponse:
    """Return validated daily candles for an NSE symbol."""
    try:
        result = candle_service.get_daily_candles(symbol, years)
    except DataProviderError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    warnings = [
        QualityWarningResponse(
            code=warning.code, message=warning.message, day=warning.day
        )
        for warning in check_candles(result.candles)
    ]

    return CandlesResponse(
        symbol=symbol.strip().upper(),
        source=result.source,
        count=len(result.candles),
        warnings=warnings,
        candles=result.candles,
    )