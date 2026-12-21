# FinSight AI

An educational, full-stack financial research and analytics workspace. This continuation preserves the previous FastAPI/Yahoo Finance services, schemas, 34 original tests, React/TypeScript/Vite foundation, and stock search. It replaces the placeholder screens with functional modules.

**Important:** For educational use only. No real order placement or investment advice. Yahoo Finance is unofficial and may return incomplete, delayed, unavailable or unadjusted data. No prices are fabricated when a provider fails.

## Quick start (Windows)

Requirements: Python 3.12, Node.js 24, npm and internet during initial setup and market requests. Git is optional.

1. Extract the ZIP into a **new** folder (do not overwrite your previous Git repository yet).
2. Double-click **setup.bat**. It creates a project-specific Python virtual environment, restores local environment files, installs requirements and runs backend tests, frontend build and lint.
3. Double-click **start.bat**. Two terminal windows start the local servers. Keep both open.
4. Open http://localhost:5173. The API documentation is http://127.0.0.1:8000/docs.

If Windows blocks batch files or a port is busy, run the manual steps below. Do not disable TLS verification. Check your network/certificates if dependency downloads fail.

### Manual commands in Windows CMD

From the extracted project directory:

```cmd
copy .env.example .env
copy frontend\.env.example frontend\.env.local
py -3.12 -m venv backend\.venv
backend\.venv\Scripts\activate.bat
cd backend
python -m pip install -r requirements.txt
python -m pytest -v
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second CMD window, navigate to the extracted FinSight-AI directory and run:

```cmd
cd frontend
npm ci
npm run build
npm run lint
npm run dev -- --host 127.0.0.1 --port 5173
```

Use http://localhost:5173. Register under Settings to enable portfolio, watchlist, paper trading and assistant. The other research modules do not require an account. The database is created automatically in data/finsight.sqlite3. Back it up before deleting the folder. Each account has its own data, with PBKDF2-hashed passwords and expiring opaque session tokens.

### Optional AI models

Core features run without API keys. The assistant retrieves relevant document chunks locally using TF-IDF similarity. It can also include a latest-available quote when a symbol is supplied. Local retrieval returns evidence, not a pretend LLM response.

To enable Gemini, edit root .env and set GEMINI_API_KEY to your own authorized key. GEMINI_MODEL is configurable; change it to a model available to your account if needed. Restart the backend. The assistant will send a question and retrieved excerpts to Google only if you opt in by checking Use Gemini. Quotas, availability and service terms depend on your Google account. Never commit .env or paste real keys in chats.

Optional XGBoost, LSTM and FinBERT:
```cmd
cd backend
.venv\Scripts\python.exe -m pip install -r requirements-optional.txt
```
Select the respective model from Forecast Lab or News Sentiment. FinBERT downloads model weights on first use; PyTorch is large and may need several GB. Default models (random forest, linear regression, keyword sentiment) do not need these optional packages.

## Feature map

| Screen | Functions |
|---|---|
| Dashboard | Four global indices, selectable market trend and workspace shortcuts |
| Stock Analysis | Debounced company search, latest quote, candlestick/line chart, range buttons, volume, SMA/EMA, RSI, MACD, Bollinger bands, ATR and company fundamentals |
| Compare & Screen | Compare up to 8 symbols on common trading dates; normalized chart and quote-filter table |
| Forecast Lab | On-demand linear regression/random forest; optional XGBoost/LSTM, chronological 80/20 evaluation, MAE/RMSE, persistence baseline, feature weights, empirical error band |
| News Sentiment | Yahoo headlines, positive/negative/neutral keyword labels, filter; optional FinBERT |
| AI Assistant | Local per-user research text and PDF import (text extraction only), TF-IDF retrieval with excerpts, quote evidence and optional Gemini generation |
| Portfolio | Manual holdings by lot, grouped currency valuation and unrealized P&L, position allocation, historical fixed-weight portfolio risk |
| Watchlist | Saved instruments, latest quotes, checked-on-refresh price thresholds |
| Paper Trading | Virtual INR/USD cash, simulated buy/sell at latest timestamped quote, positions and order history |
| Risk & Backtesting | Historical drawdown, volatility, VaR, zero-risk-free Sharpe, configurable next-open long-only SMA crossover simulation with combined trading cost |
| Settings | Account registration/login/logout, API docs, Gemini status |

## Architecture

React + TypeScript + Tailwind + Vite → FastAPI → cached Yahoo Finance provider, Pandas/NumPy + scikit-learn analytics, SQLite, local retrieval + optional Gemini.

The existing API remains compatible:
- GET /api/health
- GET /api/market/history/{symbol}
- GET /api/market/search?q=...
- GET /api/market/quote/{symbol}
- GET /api/market/company/{symbol}

See /docs for new analytics, research, account, trading and portfolio endpoints. Market quote/search cache 120 seconds, history 300 seconds, company fundamentals 900 seconds. Cache is bounded and process-local; provider failures are returned as errors. Do not interpret cache age as exchange timestamp.

## Financial methodology

Historical prices are daily, unadjusted, and may include an incomplete current session. Splits/other corporate actions can distort unadjusted returns, forecasts and backtests. RSI/ATR use exponential smoothing; missing indicator warm-up values are null. Relative comparisons use the first common date = 100 and do not convert currencies. Forecast features use data available at the daily close, labels predict the next session return, and the chronological holdout uses a fixed model trained only on earlier samples. After measuring holdout error, the final price estimate is refit on all labeled data. Error band uses the 90th percentile of held-out absolute errors, not a calibrated confidence interval. If a model underperforms the baseline, the interface states that.

Portfolio P&L and market value are partial when quotes are unavailable or currency mismatches; no mixed-currency totals. Portfolio risk is a hypothetical fixed-weight estimate, not account return history. VaR estimates past losses, not maximum possible loss. Backtesting uses a signal from the preceding close and trades at the next open, with combined fees/slippage parameter. Paper trades are local simulated fills, not brokerage orders; current open/closed status is not an execution guarantee. No background alert scheduler.

## Scope and limitations

This is a local-first, portfolio-ready educational MVP. SQLite was chosen to avoid a mandatory database service. PostgreSQL migrations, a multi-provider licensed market feed (Finnhub etc.), server-side production rate limits, secure public deployment, automated notification delivery, FAISS/dense embeddings and OCR for scanned PDFs are not implemented. The lightweight RAG module uses sparse TF-IDF retrieval with optional generation, not FAISS. FinBERT, LSTM and XGBoost are optional and are not part of the core test dependency set. The PDF import is limited to 2 MB, 80 pages and 100,000 extracted characters.

Accounts use local bearer sessions stored in browser localStorage. The application binds to loopback by default; it is not hardened for a public server. For public deployment add TLS, secure cookie/session design, rate limiting, password recovery, security review, managed secrets and data-provider license review. Use unique passwords for this local app.

## Tests and project history

Run `python -m pytest -v` from backend, and `npm run build` / `npm run lint` from frontend. See DEVELOPMENT_PROGRESS.md and docs/VERIFICATION.md for test results. Keep the original repository and merge these changes only after testing locally; this ZIP intentionally excludes Git history, secrets, installed packages, generated data and trained weights.

Suggested commit after verification:
```cmd
git add .
git commit -m "feat: complete FinSight AI local research and analytics workspace"
```

## Optional container setup

If Docker Engine/Desktop and Compose are installed, run `docker compose up --build` from the project root and visit http://localhost:5173. The compose configuration binds ports to loopback and persists the database in a named volume. Docker and GitHub Actions recipes are included but were not executed in this environment.
