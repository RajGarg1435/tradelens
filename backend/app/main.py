"""TradeLens backend entry point."""

from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel

from app.analysis.backtest import run_backtest
from app.analysis.backtest_metrics import buy_and_hold_curve, compute_metrics
from app.analysis.indicator_rows import build_indicator_rows
from app.analysis.indicators import atr
from app.analysis.ml_signal import ML_DISCLAIMER, build_ml_signal
from app.analysis.pattern_scan import scan_patterns
from app.analysis.risk import RiskPlan, calculate_risk_plan
from app.analysis.signal import build_signal
from app.analysis.signal_history import build_signal_history
from app.analysis.support_resistance import Level, analyze_levels
from app.auth.routes import auth_router, require_user
from app.data.cache import CandleCache
from app.data.instruments import load_instruments, search_instruments
from app.data.manager import DataManager
from app.data.market_hours import drop_incomplete_candle
from app.data.models import Candle
from app.data.provider import DataProviderError
from app.data.quality import check_candles
from app.data.service import CandleService
from app.data.yfinance_provider import YFinanceProvider

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BACKEND_DIR / "data" / "tradelens.db"
RESOURCES_DIR = BACKEND_DIR / "resources"
ATR_PERIOD = 14
DEFAULT_COST_RATE = 0.001
SIGNAL_DISCLAIMER = "For analysis only. Not investment advice."
BACKTEST_DISCLAIMER = (
    "Past performance does not guarantee future results. "
    "For analysis only. Not investment advice."
)

app = FastAPI(
    title="TradeLens API",
    description="Backend service for the TradeLens stock analysis application.",
    version="0.1.0",
    dependencies=[Depends(require_user)],
)
app.include_router(auth_router)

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


class RiskPlanResponse(BaseModel):
    """Stop-loss, target and position size for one trade idea."""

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


class RiskResponse(BaseModel):
    """A risk plan for one instrument, based on its latest ATR."""

    symbol: str
    source: str
    as_of: date
    atr_period: int
    plan: RiskPlanResponse


class IndicatorRowResponse(BaseModel):
    """Indicator values for one trading day. Null means not enough history."""

    day: date
    close: float
    sma_50: float | None
    sma_200: float | None
    rsi_14: float | None
    macd: float | None
    macd_signal: float | None
    macd_histogram: float | None
    atr_14: float | None


class IndicatorsResponse(BaseModel):
    """Daily indicator rows for one instrument."""

    symbol: str
    source: str
    count: int
    rows: list[IndicatorRowResponse]


class PatternMatchResponse(BaseModel):
    """One candlestick pattern found on one trading day."""

    day: date
    pattern: str
    bias: str
    trend: str | None


class PatternsResponse(BaseModel):
    """Candlestick patterns found in the completed candles of one instrument."""

    symbol: str
    source: str
    as_of: date
    count: int
    matches: list[PatternMatchResponse]


class LevelResponse(BaseModel):
    """One support or resistance zone."""

    price: float
    touches: int
    low: float
    high: float


class LevelsResponse(BaseModel):
    """Support and resistance zones around the latest completed close."""

    symbol: str
    source: str
    as_of: date
    price: float
    supports: list[LevelResponse]
    resistances: list[LevelResponse]


class SignalComponentResponse(BaseModel):
    """One expert's vote in the signal, with the reason for it."""

    name: str
    score: int
    reason: str


class SignalResponse(BaseModel):
    """The BUY, HOLD or AVOID signal for the latest completed day."""

    symbol: str
    source: str
    as_of: date
    label: str
    score: int
    max_score: int
    components: list[SignalComponentResponse]
    disclaimer: str


class MlSignalResponse(BaseModel):
    """The machine-learning probability of a higher close, with its track record.

    ``beats_baseline`` is true only when the model was more accurate on newer
    data than always guessing the most common outcome.
    """

    symbol: str
    source: str
    as_of: date
    model: str
    horizon_days: int
    probability_up: float
    test_accuracy: float
    majority_accuracy: float
    beats_baseline: bool
    train_rows: int
    test_rows: int
    disclaimer: str


class MetricsResponse(BaseModel):
    """Performance summary of one equity curve. Returns are fractions."""

    total_return: float
    annual_return: float
    max_drawdown: float
    sharpe_ratio: float | None
    win_rate: float | None
    trades: int


class TradeResponse(BaseModel):
    """One completed backtest trade. ``pnl`` is net of charges."""

    entry_day: date
    exit_day: date
    entry_price: float
    exit_price: float
    quantity: int
    exit_reason: str
    pnl: float


class EquityPointResponse(BaseModel):
    """Account value at the close of one day."""

    day: date
    equity: float


class BacktestResponse(BaseModel):
    """Backtest of the signal strategy next to buy-and-hold."""

    symbol: str
    source: str
    period_start: date
    period_end: date
    capital: float
    cost_rate: float
    strategy: MetricsResponse
    buy_and_hold: MetricsResponse
    trades: list[TradeResponse]
    strategy_curve: list[EquityPointResponse]
    buy_and_hold_curve: list[EquityPointResponse]
    disclaimer: str


def clean_completed_candles(candles: list[Candle]) -> list[Candle]:
    """Drop today's unfinished candle and candles with a suspected bad tick.

    Raises a 422 error when nothing is left to analyse.
    """
    completed = drop_incomplete_candle(candles)
    bad_days = {
        warning.day
        for warning in check_candles(completed)
        if warning.code == "WIDE_RANGE"
    }
    clean = [candle for candle in completed if candle.day not in bad_days]
    if not clean:
        raise HTTPException(
            status_code=422, detail="No completed candles are available."
        )
    return clean


def to_level_response(level: Level) -> LevelResponse:
    """Convert a level to its response model with the price rounded."""
    return LevelResponse(
        price=round(level.price, 2),
        touches=level.touches,
        low=level.low,
        high=level.high,
    )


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


@app.get("/indicators/{symbol}", response_model=IndicatorsResponse)
def get_indicators(
    symbol: str, years: int = Query(default=2, ge=1, le=10)
) -> IndicatorsResponse:
    """Return SMA, RSI, MACD and ATR values for each trading day."""
    try:
        result = candle_service.get_daily_candles(symbol, years)
    except DataProviderError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    rows = [
        IndicatorRowResponse(**asdict(row))
        for row in build_indicator_rows(result.candles)
    ]

    return IndicatorsResponse(
        symbol=symbol.strip().upper(),
        source=result.source,
        count=len(rows),
        rows=rows,
    )


@app.get("/patterns/{symbol}", response_model=PatternsResponse)
def get_patterns(
    symbol: str, years: int = Query(default=1, ge=1, le=10)
) -> PatternsResponse:
    """Return candlestick patterns found in completed trading days only."""
    try:
        result = candle_service.get_daily_candles(symbol, years)
    except DataProviderError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    candles = drop_incomplete_candle(result.candles)
    if not candles:
        raise HTTPException(
            status_code=422, detail="No completed candles are available."
        )

    ignore_days = {
        warning.day
        for warning in check_candles(candles)
        if warning.code == "WIDE_RANGE"
    }
    matches = [
        PatternMatchResponse(**asdict(match))
        for match in scan_patterns(candles, ignore_days=ignore_days)
    ]

    return PatternsResponse(
        symbol=symbol.strip().upper(),
        source=result.source,
        as_of=candles[-1].day,
        count=len(matches),
        matches=matches,
    )


@app.get("/levels/{symbol}", response_model=LevelsResponse)
def get_levels(
    symbol: str,
    years: int = Query(default=2, ge=1, le=10),
    limit: int = Query(default=3, ge=1, le=10),
) -> LevelsResponse:
    """Return the nearest support and resistance zones around the latest close.

    ``limit`` is the maximum number of zones returned on each side.
    """
    try:
        result = candle_service.get_daily_candles(symbol, years)
    except DataProviderError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    candles = clean_completed_candles(result.candles)
    levels = analyze_levels(candles)

    return LevelsResponse(
        symbol=symbol.strip().upper(),
        source=result.source,
        as_of=candles[-1].day,
        price=levels.price,
        supports=[to_level_response(level) for level in levels.supports[:limit]],
        resistances=[
            to_level_response(level) for level in levels.resistances[:limit]
        ],
    )


@app.get("/signal/{symbol}", response_model=SignalResponse)
def get_signal(
    symbol: str, years: int = Query(default=2, ge=1, le=10)
) -> SignalResponse:
    """Return the rule-based signal for the latest completed trading day."""
    try:
        result = candle_service.get_daily_candles(symbol, years)
    except DataProviderError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    candles = clean_completed_candles(result.candles)
    latest_row = build_indicator_rows(candles)[-1]
    signal = build_signal(
        latest_row, scan_patterns(candles), analyze_levels(candles)
    )

    return SignalResponse(
        symbol=symbol.strip().upper(),
        source=result.source,
        as_of=latest_row.day,
        label=signal.label,
        score=signal.score,
        max_score=signal.max_score,
        components=[
            SignalComponentResponse(**asdict(component))
            for component in signal.components
        ],
        disclaimer=SIGNAL_DISCLAIMER,
    )


@app.get("/ml/{symbol}", response_model=MlSignalResponse)
def get_ml_signal(
    symbol: str,
    years: int = Query(default=5, ge=1, le=10),
    model: Literal["logistic", "xgboost"] = "logistic",
) -> MlSignalResponse:
    """Return the chance of a higher close in 5 trading days.

    The response also reports how the model did on newer data and whether it
    beat the trivial strategy of always guessing the most common outcome.
    """
    try:
        result = candle_service.get_daily_candles(symbol, years)
    except DataProviderError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    candles = clean_completed_candles(result.candles)
    try:
        signal = build_ml_signal(candles, model_name=model)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    return MlSignalResponse(
        symbol=symbol.strip().upper(),
        source=result.source,
        as_of=signal.as_of,
        model=signal.model,
        horizon_days=signal.horizon_days,
        probability_up=round(signal.probability_up, 4),
        test_accuracy=round(signal.test_accuracy, 4),
        majority_accuracy=round(signal.majority_accuracy, 4),
        beats_baseline=signal.beats_baseline,
        train_rows=signal.train_rows,
        test_rows=signal.test_rows,
        disclaimer=ML_DISCLAIMER,
    )


@app.get("/backtest/{symbol}", response_model=BacktestResponse)
def get_backtest(
    symbol: str,
    years: int = Query(default=5, ge=1, le=10),
    capital: float = Query(default=100_000.0, gt=0),
    risk_percent: float = Query(default=1.0, gt=0, le=100),
    atr_multiplier: Literal[1.0, 1.5, 2.0] = 1.5,
    reward_to_risk: float = Query(default=2.0, gt=0),
    cost_rate: float = Query(default=DEFAULT_COST_RATE, ge=0, le=0.05),
) -> BacktestResponse:
    """Backtest the signal strategy and compare it with buy-and-hold."""
    try:
        result = candle_service.get_daily_candles(symbol, years)
    except DataProviderError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    candles = clean_completed_candles(result.candles)
    history = build_signal_history(candles)

    try:
        backtest = run_backtest(
            candles,
            history,
            capital=capital,
            risk_percent=risk_percent,
            atr_multiplier=atr_multiplier,
            reward_to_risk=reward_to_risk,
            cost_rate=cost_rate,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    benchmark = buy_and_hold_curve(candles, capital, cost_rate)

    return BacktestResponse(
        symbol=symbol.strip().upper(),
        source=result.source,
        period_start=candles[0].day,
        period_end=candles[-1].day,
        capital=capital,
        cost_rate=cost_rate,
        strategy=MetricsResponse(
            **asdict(compute_metrics(backtest.equity_curve, backtest.trades))
        ),
        buy_and_hold=MetricsResponse(
            **asdict(compute_metrics(benchmark, []))
        ),
        trades=[TradeResponse(**asdict(trade)) for trade in backtest.trades],
        strategy_curve=[
            EquityPointResponse(day=point.day, equity=round(point.equity, 2))
            for point in backtest.equity_curve
        ],
        buy_and_hold_curve=[
            EquityPointResponse(day=point.day, equity=round(point.equity, 2))
            for point in benchmark
        ],
        disclaimer=BACKTEST_DISCLAIMER,
    )


@app.get("/risk/{symbol}", response_model=RiskResponse)
def get_risk_plan(
    symbol: str,
    capital: float = Query(gt=0),
    risk_percent: float = Query(default=1.0, gt=0, le=100),
    atr_multiplier: Literal[1.0, 1.5, 2.0] = 1.5,
    reward_to_risk: float = Query(default=2.0, gt=0),
) -> RiskResponse:
    """Stop-loss, target and position size from the latest ATR (14)."""
    try:
        result = candle_service.get_daily_candles(symbol, years=1)
    except DataProviderError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    candles = result.candles
    atr_values = atr(
        [candle.high for candle in candles],
        [candle.low for candle in candles],
        [candle.close for candle in candles],
        period=ATR_PERIOD,
    )
    latest_atr = atr_values[-1]
    if latest_atr is None:
        raise HTTPException(
            status_code=422,
            detail=f"Not enough history to calculate ATR({ATR_PERIOD}).",
        )

    try:
        plan: RiskPlan = calculate_risk_plan(
            entry=candles[-1].close,
            atr=latest_atr,
            capital=capital,
            risk_percent=risk_percent,
            atr_multiplier=atr_multiplier,
            reward_to_risk=reward_to_risk,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    return RiskResponse(
        symbol=symbol.strip().upper(),
        source=result.source,
        as_of=candles[-1].day,
        atr_period=ATR_PERIOD,
        plan=RiskPlanResponse(**plan.__dict__),
    )