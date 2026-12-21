# Verification report

Date: 21 December 2026.

## Automated checks

- Backend: **55 passed** (34 original regression tests + 21 new tests). Final Linux test run using Python 3.12.16 and pinned FastAPI 0.115.6/Pydantic 2.10.4/yfinance 1.8.0. Tests use deterministic fixtures for financial calculations, provider errors, account isolation, retrieval and paper trades. Tests are not a claim of forecast accuracy.
- Frontend: TypeScript production build passed, Oxlint passed without source warnings/errors, Node 24.24.0 and Vite 8.4.2.
- Clean dependency installation succeeded in this environment. The initial supplied Windows versions are compatible with the intended scripts, but the batch scripts were not run on Windows here.
- Local Uvicorn and Vite servers started successfully.
- Live Yahoo Finance API checks returned HTTP 200: health, Reliance search, AAPL quote, AAPL company information, AAPL 5-day history, AAPL 3-month indicators, AAPL news, AAPL linear regression forecast, AAPL 2-year backtest. A separate historical provider check also succeeded.
- Chromium browser smoke: dashboard and market chart, stock candlestick-to-line switch, registration, local document retrieval, watchlist add, portfolio lot add, random-forest forecast and 390px responsive width. No browser page errors in this smoke run. Real data provider was used; no demo prices substituted.
- Additional Chromium smoke passed: fully loaded stock quote and company fundamentals, normalized comparison chart, news headlines, risk/backtest chart, and successful virtual paper trade. No page errors were emitted.
- PDF fixture: extracted text and retrieved it through the assistant endpoint; invalid and blank PDFs rejected.

## Not independently verified

- Gemini generation needs an API key. The optional LSTM, XGBoost and FinBERT execution paths require additional packages/models and were not run.
- Docker Compose and GitHub Actions recipes were not executed.
- Windows batch files are provided for Python 3.12 and Node 24 but need local confirmation.
- The system is designed for local educational use, not a hardened or licensed production trading platform. Market data can be delayed or unavailable.
