"""Bounded in-process TTL cache; no fabricated or stale-on-error prices."""
from functools import wraps
from threading import RLock
from collections import OrderedDict
from time import monotonic
from app.services.yahoo_finance import YahooFinanceService

_lock=RLock()
_cache=OrderedDict()
MAX_ENTRIES=256

def clear_market_cache():
    with _lock:
        _cache.clear()

def cached(ttl):
    def decorate(fn):
        @wraps(fn)
        def call(self,*args,**kwargs):
            import inspect
            bound=inspect.signature(fn).bind(self,*args,**kwargs)
            bound.apply_defaults()
            key=(fn.__name__,tuple((k,v.strip().upper() if k=="symbol" else v) for k,v in bound.arguments.items() if k!="self"))
            with _lock:
                entry=_cache.get(key)
                if entry and monotonic()<entry[0]:
                    _cache.move_to_end(key)
                    return entry[1].model_copy(deep=True)
            value=fn(self,*args,**kwargs)
            with _lock:
                _cache[key]=(monotonic()+ttl,value.model_copy(deep=True))
                _cache.move_to_end(key)
                while len(_cache)>MAX_ENTRIES:
                    _cache.popitem(last=False)
            return value
        return call
    return decorate

class CachedMarketService(YahooFinanceService):
    @cached(120)
    def get_stock_quote(self,symbol):
        return super().get_stock_quote(symbol)
    @cached(300)
    def get_historical_data(self,symbol,period="1mo"):
        return super().get_historical_data(symbol,period)
    @cached(900)
    def get_company_info(self,symbol):
        return super().get_company_info(symbol)
    @cached(120)
    def search_stocks(self,query,limit=10):
        return super().search_stocks(query,limit)
