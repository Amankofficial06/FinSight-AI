from app.services.market_cache import CachedMarketService
from fastapi import APIRouter, HTTPException, Query
from app.analytics.financial import frame, indicators, risk, backtest, forecast
from app.services.yahoo_finance import MarketDataError

router=APIRouter(prefix="/api/analytics", tags=["Analytics"])
service=CachedMarketService()


def compute(symbol, period, fn, *args):
    try:
        history=service.get_historical_data(symbol,period)
        return {"symbol":history.symbol,"source":history.source,"adjusted":history.adjusted,
                "as_of":history.data[-1].date,"result":fn(frame(history.data),*args)}
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    except MarketDataError as exc:
        raise HTTPException(502,str(exc)) from exc


@router.get("/indicators/{symbol}")
def technical(symbol:str, period:str="1y"):
    return compute(symbol,period,indicators)


@router.get("/risk/{symbol}")
def risk_metrics(symbol:str, period:str="1y"):
    return compute(symbol,period,risk)


@router.get("/forecast/{symbol}")
def predict(symbol:str, model:str="random_forest", period:str="2y"):
    return compute(symbol,period,forecast,model)


@router.get("/backtest/{symbol}")
def simulate(symbol:str, period:str="2y", fast:int=Query(20,ge=2,le=199),slow:int=Query(50,ge=3,le=200),fee_bps:float=Query(10,ge=0,le=100)):
    return compute(symbol,period,backtest,fast,slow,fee_bps)

from concurrent.futures import ThreadPoolExecutor
from app.routers.workspace import quote_map

def symbol_list(symbols):
    items=list(dict.fromkeys(s.strip().upper() for s in symbols.split(",") if s.strip()))
    if not 1<=len(items)<=8:
        raise HTTPException(400,"Enter 1 to 8 comma-separated symbols")
    try:
        return [service.normalize_symbol(s) for s in items]
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc


@router.get("/compare")
def compare(symbols:str=Query(...,max_length=250),period:str="6mo"):
    names=symbol_list(symbols)
    def fetch(s):
        try:
            hist=service.get_historical_data(s,period)
            return s,frame(hist.data),None
        except (ValueError,MarketDataError) as exc:
            return s,None,str(exc)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(fetch,names))
    valid=[(s,df) for s,df,err in results if df is not None]
    errors={s:err for s,df,err in results if err}
    if not valid:
        raise HTTPException(502,"No comparison data available")
    # Common dates only, so all series use the same starting session.
    common=set.intersection(*(set(df.date) for _,df in valid))
    if not common:
        raise HTTPException(400,"No overlapping trading dates")
    dates=sorted(common)
    series={}
    for sym,df in valid:
        values=df.set_index("date").loc[dates,"close"]
        series[sym]=(values/values.iloc[0]*100).round(5).tolist()
    return {"symbols":list(series),"errors":errors,"source":"Yahoo Finance","points":[{"date":d,**{s:vals[i] for s,vals in series.items()}} for i,d in enumerate(dates)]}


@router.get("/screener")
def screen(symbols:str=Query(...,max_length=250)):
    names=symbol_list(symbols)
    qs=quote_map(names)
    return {"rows":[qs[s] for s in names if qs[s]],"unavailable":[s for s in names if not qs[s]],"source":"Yahoo Finance"}
