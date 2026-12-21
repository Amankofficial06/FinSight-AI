from functools import wraps
from threading import RLock
from collections import OrderedDict
from time import monotonic
import inspect

from app.services.yahoo_finance import (
    YahooFinanceService,
    MarketDataError,
)

from app.schemas.market import (
    StockQuoteResponse,
    CompanyInfoResponse,
)


_lock = RLock()
_cache = OrderedDict()
MAX_ENTRIES = 256


def clear_market_cache():
    with _lock:
        _cache.clear()


def cached(ttl):
    def decorate(fn):

        @wraps(fn)
        def call(self, *args, **kwargs):

            bound = inspect.signature(fn).bind(
                self, *args, **kwargs
            )

            bound.apply_defaults()

            key = (
                fn.__name__,
                tuple(
                    (
                        k,
                        v.strip().upper()
                        if k == "symbol"
                        else v,
                    )
                    for k, v in bound.arguments.items()
                    if k != "self"
                ),
            )

            with _lock:
                entry = _cache.get(key)

                if entry and monotonic() < entry[0]:
                    _cache.move_to_end(key)
                    return entry[1].model_copy(deep=True)

            value = fn(self, *args, **kwargs)

            with _lock:

                _cache[key] = (
                    monotonic() + ttl,
                    value.model_copy(deep=True),
                )

                _cache.move_to_end(key)

                while len(_cache) > MAX_ENTRIES:
                    _cache.popitem(last=False)

            return value

        return call

    return decorate


class CachedMarketService(YahooFinanceService):

    @cached(120)
    def get_stock_quote(self, symbol):

        symbol = self.normalize_symbol(symbol)

        try:
            return super().get_stock_quote(symbol)

        except MarketDataError:

            history = self.get_historical_data(
                symbol,
                "5d",
            )

            records = history.data

            if not records:
                raise MarketDataError(
                    f"No historical data available for {symbol}"
                )

            latest = records[-1]

            previous = (
                records[-2].close
                if len(records) >= 2
                else None
            )

            change = (
                round(latest.close - previous, 4)
                if previous is not None
                else None
            )

            change_percent = (
                round(change / previous * 100, 4)
                if previous and change is not None
                else None
            )

            names = {
                "^GSPC": "S&P 500",
                "^IXIC": "NASDAQ Composite",
                "^NSEI": "NIFTY 50",
                "^BSESN": "SENSEX",
            }

            return StockQuoteResponse(
                symbol=symbol,
                name=names.get(symbol, symbol),
                source="Yahoo Finance - Daily History",
                market_state="DAILY BAR",
                market_time=latest.date,
                current_price=latest.close,
                previous_close=previous,
                price_change=change,
                change_percent=change_percent,
                open=latest.open,
                day_high=latest.high,
                day_low=latest.low,
                volume=latest.volume,
            )

    @cached(300)
    def get_historical_data(self, symbol, period="1mo"):

        return super().get_historical_data(
            symbol,
            period,
        )

    @cached(900)
    def get_company_info(self, symbol):

        symbol = self.normalize_symbol(symbol)

        try:
            return super().get_company_info(symbol)

        except MarketDataError as original_error:

            try:
                response = self.search_stocks(
                    symbol,
                    limit=5,
                )

            except MarketDataError:
                raise original_error

            match = next(
                (
                    item
                    for item in response.results
                    if item.symbol.upper() == symbol
                ),
                None,
            )

            if match is None:
                raise original_error

            return CompanyInfoResponse(
                symbol=symbol,
                name=match.name,
                source="Yahoo Finance - Search Metadata",
                description=(
                    "Full company fundamentals are unavailable. "
                    "Only available search metadata is shown."
                ),
                sector=match.sector,
                industry=match.industry,
                exchange=match.exchange,
                quote_type=match.quote_type,
            )

    @cached(120)
    def search_stocks(self, query, limit=10):

        return super().search_stocks(
            query,
            limit,
        )