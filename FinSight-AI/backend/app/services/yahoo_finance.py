import re
import math

from datetime import datetime, timezone

import yfinance as yf

from app.schemas.market import (
    HistoricalPrice,
    HistoricalDataResponse,
    StockSearchResult,
    StockSearchResponse,
    StockQuoteResponse,
    CompanyInfoResponse,
)

class MarketDataError(Exception):
    pass


class YahooFinanceService:

    @staticmethod
    def normalize_symbol(symbol: str) -> str:
        symbol = symbol.strip().upper()

        if not re.fullmatch(
            r"[A-Z0-9.^=_-]{1,30}", symbol
        ):
            raise ValueError("Invalid stock symbol")

        return symbol

    def get_historical_data(
        self,
        symbol: str,
        period: str = "1mo",
    ) -> HistoricalDataResponse:

        symbol = self.normalize_symbol(symbol)

        allowed_periods = {
            "5d",
            "1mo",
            "3mo",
            "6mo",
            "1y",
            "2y",
            "5y",
            "max",
        }

        if period not in allowed_periods:
            raise ValueError("Invalid historical period")

        try:
            ticker = yf.Ticker(symbol)

            history = ticker.history(
                period=period,
                interval="1d",
                auto_adjust=False,
                timeout=10,
                raise_errors=True,
            )

        except Exception as exc:
            raise MarketDataError(
                f"Unable to retrieve data for {symbol}"
            ) from exc

        if history.empty:
            raise MarketDataError(
                f"No historical data found for {symbol}"
            )

        history = history.dropna(
            subset=[
                "Open",
                "High",
                "Low",
                "Close",
                "Volume",
            ]
        )

        records = []

        for date, row in history.sort_index().iterrows():
            if any(self._safe_float(row[field]) is None for field in ("Open","High","Low","Close","Volume")):
                continue
            if min(row["Open"],row["High"],row["Low"],row["Close"]) <= 0 or row["Volume"] < 0:
                continue

            records.append(
                HistoricalPrice(
                    date=date.strftime("%Y-%m-%d"),
                    open=round(float(row["Open"]), 4),
                    high=round(float(row["High"]), 4),
                    low=round(float(row["Low"]), 4),
                    close=round(float(row["Close"]), 4),
                    volume=int(row["Volume"]),
                )
            )

        if not records:
            raise MarketDataError(
                f"No valid price records for {symbol}"
            )

        return HistoricalDataResponse(
            symbol=symbol,
            period=period,
            interval="1d",
            source="Yahoo Finance",
            adjusted=False,
            count=len(records),
            data=records,
        )

    def search_stocks(
        self,
        query: str,
        limit: int = 10,
    ) -> StockSearchResponse:

        query = query.strip()

        if not 1 <= len(query) <= 100:
            raise ValueError(
                "Search query must contain 1 to 100 characters"
            )

        if not 1 <= limit <= 20:
            raise ValueError(
                "Search limit must be between 1 and 20"
            )

        try:
            search = yf.Search(
                query,
                max_results=limit * 2,
                news_count=0,
                lists_count=0,
                timeout=10,
                raise_errors=True,
            )

            quotes = search.quotes

        except Exception as exc:
            raise MarketDataError(
                "Unable to search financial instruments"
            ) from exc

        allowed_types = {
            "EQUITY",
            "ETF",
            "INDEX",
        }

        results = []
        seen_symbols = set()

        for quote in quotes:

            symbol = quote.get("symbol")
            quote_type = quote.get("quoteType")

            if not symbol:
                continue

            if quote_type not in allowed_types:
                continue

            if symbol in seen_symbols:
                continue

            seen_symbols.add(symbol)

            results.append(
                StockSearchResult(
                    symbol=symbol,
                    name=(
                        quote.get("longname")
                        or quote.get("shortname")
                        or symbol
                    ),
                    exchange=quote.get("exchDisp"),
                    exchange_code=quote.get("exchange"),
                    quote_type=quote_type,
                    sector=quote.get("sector"),
                    industry=quote.get("industry"),
                )
            )

            if len(results) >= limit:
                break

        return StockSearchResponse(
            query=query,
            source="Yahoo Finance",
            count=len(results),
            results=results,
        )

    @staticmethod
    def _safe_float(value) -> float | None:
        if value is None:
            return None

        try:
            number = float(value)

            if not math.isfinite(number):
                return None

            return number

        except (TypeError, ValueError, OverflowError):
            return None

    @staticmethod
    def _safe_int(value) -> int | None:
        if value is None:
            return None

        try:
            return int(value)

        except (TypeError, ValueError, OverflowError):
            return None

    @staticmethod
    def _format_market_time(value) -> str | None:
        if value is None:
            return None

        try:
            return datetime.fromtimestamp(
                float(value),
                tz=timezone.utc,
            ).isoformat()

        except (
            TypeError,
            ValueError,
            OverflowError,
            OSError,
        ):
            return None

    def _get_ticker_info(self, symbol: str) -> dict:

        symbol = self.normalize_symbol(symbol)

        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info

        except Exception as exc:
            raise MarketDataError(
                f"Unable to retrieve information for {symbol}"
            ) from exc

        if not isinstance(info, dict) or not info:
            raise MarketDataError(
                f"No information found for {symbol}"
            )

        if not info.get("symbol"):
            raise MarketDataError(
                f"No valid information found for {symbol}"
            )

        return info
    def get_stock_quote(
        self,
        symbol: str,
    ) -> StockQuoteResponse:

        symbol = self.normalize_symbol(symbol)

        info = self._get_ticker_info(symbol)

        current_price = self._safe_float(
            info.get("regularMarketPrice")
        )

        if current_price is None:
            current_price = self._safe_float(
                info.get("currentPrice")
            )

        if current_price is None:
            raise MarketDataError(
                f"No stock price available for {symbol}"
            )

        previous_close = self._safe_float(
            info.get("regularMarketPreviousClose")
        )

        if previous_close is None:
            previous_close = self._safe_float(
                info.get("previousClose")
            )

        price_change = None
        change_percent = None

        if previous_close is not None:
            price_change = round(
                current_price - previous_close,
                4,
            )

            if previous_close > 0:
                change_percent = round(
                    (
                        (current_price - previous_close)
                        / previous_close
                    ) * 100,
                    4,
                )

        return StockQuoteResponse(
            symbol=symbol,
            name=(
                info.get("longName")
                or info.get("shortName")
                or symbol
            ),
            source="Yahoo Finance",

            currency=info.get("currency"),

            exchange=(
                info.get("fullExchangeName")
                or info.get("exchange")
            ),

            market_state=info.get("marketState"),

            market_time=self._format_market_time(
                info.get("regularMarketTime")
            ),

            current_price=current_price,
            previous_close=previous_close,
            price_change=price_change,
            change_percent=change_percent,

            open=self._safe_float(
                info.get("open")
            ),

            day_high=self._safe_float(
                info.get("dayHigh")
            ),

            day_low=self._safe_float(
                info.get("dayLow")
            ),

            volume=self._safe_int(
                info.get("volume")
            ),

            market_cap=self._safe_int(
                info.get("marketCap")
            ),

            fifty_two_week_high=self._safe_float(
                info.get("fiftyTwoWeekHigh")
            ),

            fifty_two_week_low=self._safe_float(
                info.get("fiftyTwoWeekLow")
            ),
        )

    def get_company_info(
        self,
        symbol: str,
    ) -> CompanyInfoResponse:

        symbol = self.normalize_symbol(symbol)

        info = self._get_ticker_info(symbol)

        return CompanyInfoResponse(
            symbol=symbol,

            name=(
                info.get("longName")
                or info.get("shortName")
                or symbol
            ),

            source="Yahoo Finance",

            description=info.get(
                "longBusinessSummary"
            ),

            sector=info.get("sector"),
            industry=info.get("industry"),

            website=info.get("website"),
            city=info.get("city"),
            state=info.get("state"),
            country=info.get("country"),

            employees=self._safe_int(
                info.get("fullTimeEmployees")
            ),

            exchange=(
                info.get("fullExchangeName")
                or info.get("exchange")
            ),

            currency=info.get("currency"),
            quote_type=info.get("quoteType"),

            market_cap=self._safe_int(
                info.get("marketCap")
            ),

            trailing_pe=self._safe_float(
                info.get("trailingPE")
            ),

            forward_pe=self._safe_float(
                info.get("forwardPE")
            ),

            dividend_yield_percent=self._safe_float(
                info.get("dividendYield")
            ),
        )
