# TradeLens

TradeLens is a personal stock analysis and trading-journal application for NSE equities and ETFs. It combines an Android client written in Kotlin with a Python FastAPI backend that runs on the developer's own computer.

The application is read-only. It never places orders.

## Project status

| Part | Status |
|---|---|
| Requirements (SRS) and design | Complete, in `docs/` |
| Backend (FastAPI) | Core features implemented and tested |
| Android app (Kotlin, Jetpack Compose) | Not started |

## What the backend does today

- Daily candles for NSE symbols from yfinance, validated and cached in SQLite
- Data-quality checks (duplicates, bad ticks, missing days, large moves)
- Indicators: SMA 50 and 200, RSI (14), MACD (12, 26, 9), ATR (14)
- Candlestick patterns with trend context: Hammer, Bullish and Bearish Engulfing, Doji
- Support and resistance zones from swing highs and lows
- A rule-based BUY, HOLD or AVOID signal built from five votes, each with a reason
- ATR-based stop-loss, target and position-size calculator
- Backtest of the rule-based strategy with charges, compared with buy-and-hold
- A machine-learning probability of a higher close in five trading days, reported next to its accuracy on newer data and the accuracy of always guessing the most common outcome
- Login with a salted password hash, expiring tokens and a temporary lock after repeated failures. Every endpoint needs a token except `/health` and `/auth/login`.

## Findings so far

These results come from the project's own backtests and model evaluations. They are reported as they are.

- The rule-based signal showed little edge outside one strongly trending gold ETF. Risk-based position sizing kept drawdowns small, but returns trailed buy-and-hold on most symbols tested.
- The machine-learning models (logistic regression and a small XGBoost model) did not beat the majority-class baseline in a walk-forward test across 12 large NSE stocks. The API therefore returns a `beats_baseline` flag so a weak model is never presented as reliable.

## API

All endpoints except the first two need `Authorization: Bearer <token>`.

| Endpoint | Purpose |
|---|---|
| `GET /health` | Service check (public) |
| `POST /auth/login` | Exchange username and password for a token (public) |
| `GET /search?q=` | Find NSE equities and ETFs |
| `GET /candles/{symbol}` | Validated daily candles with quality warnings |
| `GET /indicators/{symbol}` | Indicator values per day |
| `GET /patterns/{symbol}` | Candlestick patterns |
| `GET /levels/{symbol}` | Nearest support and resistance zones |
| `GET /signal/{symbol}` | Rule-based signal with reasons |
| `GET /ml/{symbol}` | Machine-learning probability and its track record |
| `GET /backtest/{symbol}` | Strategy and buy-and-hold results |
| `GET /risk/{symbol}` | Stop-loss, target and position size |

Interactive documentation is available at `/docs` while the server runs.

## Run the backend (Windows)

Requires Python 3.13.

```
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create the settings file. Secrets live in `backend/.env`, which is excluded from Git.

```
copy .env.example .env
python -m app.auth.hash_cli
python -c "import secrets; print(secrets.token_hex(32))"
```

Put the printed password hash and the random secret into `.env` as `TRADELENS_PASSWORD_HASH` and `TRADELENS_TOKEN_SECRET`, and set `TRADELENS_USERNAME`. Then start the server:

```
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`, call `POST /auth/login`, press **Authorize** and paste the token to try the other endpoints.

## Run the tests

```
cd backend
python -m pytest
```

The suite covers indicator, risk and backtest calculations against hand-calculated values, look-ahead protection in the signal and the machine-learning features, the API, and the login security rules.

## Repository layout

- `backend/`: Python FastAPI service
- `android/`: Kotlin Android application (to be built)
- `docs/`: requirements and design documents

## Known limitations

- The only data source is yfinance. Groww integration is planned but not built.
- Missing-trading-day detection uses a tolerance instead of an NSE holiday calendar.
- Prices are not independently cross-checked against NSE files.
- The login lock is kept in memory and is cleared when the server restarts.
- The backend is designed for one user on a local network, not for the public internet.

## Disclaimer

This is a personal educational project. It is read-only and does not place orders. Model output is a probability, not a guarantee, and nothing in this project is financial advice.

## License

MIT