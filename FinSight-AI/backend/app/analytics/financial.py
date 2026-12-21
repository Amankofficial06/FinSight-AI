"""Daily-bar analytics. Inputs are sorted, positive, unadjusted prices."""
import math
import numpy as np
import pandas as pd


def frame(records):
    df = pd.DataFrame([r.model_dump() if hasattr(r, "model_dump") else r for r in records])
    if df.empty:
        raise ValueError("No historical prices")
    df = df.sort_values("date").drop_duplicates("date").reset_index(drop=True)
    df = df[np.isfinite(df["close"]) & (df["close"] > 0)]
    if df.empty:
        raise ValueError("No valid closing prices")
    return df.reset_index(drop=True)


def finite(v):
    return round(float(v), 6) if v is not None and math.isfinite(float(v)) else None


def indicators(df):
    c = df.close
    delta = c.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    rsi = 100 - 100/(1+gain/loss.replace(0, np.nan))
    rsi = rsi.mask((loss == 0) & (gain > 0), 100).mask((loss == 0) & (gain == 0), 50)
    mid = c.rolling(20).mean()
    std = c.rolling(20).std(ddof=0)
    fast = c.ewm(span=12, adjust=False, min_periods=12).mean()
    slow = c.ewm(span=26, adjust=False, min_periods=26).mean()
    macd = fast-slow
    true_range = pd.concat([df.high-df.low, (df.high-c.shift()).abs(), (df.low-c.shift()).abs()],axis=1).max(axis=1)
    values = pd.DataFrame({"sma20":mid,"sma50":c.rolling(50).mean(),"ema20":c.ewm(span=20,adjust=False,min_periods=20).mean(),
      "rsi14":rsi,"macd":macd,"macd_signal":macd.ewm(span=9,adjust=False,min_periods=9).mean(),
      "bb_upper":mid+2*std,"bb_lower":mid-2*std,"atr14":true_range.ewm(alpha=1/14,adjust=False,min_periods=14).mean()})
    return [{"date":d, **{k:finite(v) for k,v in row.items()}} for d,row in zip(df.date, values.to_dict("records"))]


def risk(df):
    if len(df)<3:
        raise ValueError("At least three price observations required")
    ret = df.close.pct_change().dropna()
    dd = df.close/df.close.cummax()-1
    vol = ret.std()
    return {"observations":len(df), "total_return_pct":finite((df.close.iloc[-1]/df.close.iloc[0]-1)*100),
            "annual_volatility_pct":finite(vol*np.sqrt(252)*100),
            "max_drawdown_pct":finite(dd.min()*100),
            "daily_var95_pct":finite(max(0,-np.quantile(ret,0.05))*100),
            "sharpe_zero_rf":finite(ret.mean()/vol*np.sqrt(252)) if vol>0 else None,
            "method":"Daily close returns; 252 sessions/year; historical quantile VaR; zero risk-free Sharpe."}


def backtest(df, fast=20, slow=50, fee_bps=10):
    if not 2<=fast<slow<=200 or len(df)<=slow+2:
        raise ValueError("Require 2 <= fast < slow <= 200 and sufficient history")
    if (df.open<=0).any() or not np.isfinite(df.open).all():
        raise ValueError("Invalid opening prices")
    # Position at today's open is determined only by yesterday's completed close.
    signal=(df.close.rolling(fast).mean()>df.close.rolling(slow).mean()).astype(int).shift(1).fillna(0)
    cash=10000.0; shares=0.0; trades=0; curve=[]
    fee=fee_bps/10000
    for i,row in df.iterrows():
        if signal.iloc[i] and shares==0:
            shares=cash/(row.open*(1+fee)); cash=0; trades+=1
        elif not signal.iloc[i] and shares:
            cash=shares*row.open*(1-fee); shares=0; trades+=1
        equity=cash+shares*row.close
        curve.append({"date":row.date,"strategy":finite(equity),"benchmark":finite(10000*row.close/df.close.iloc[0])})
    equity=np.array([p["strategy"] for p in curve])
    return {"return_pct":finite((equity[-1]/10000-1)*100),"benchmark_pct":finite((df.close.iloc[-1]/df.close.iloc[0]-1)*100),
            "max_drawdown_pct":finite((equity/np.maximum.accumulate(equity)-1).min()*100),"trades":trades,"curve":curve,
            "method":"Long-only SMA crossover, next-open execution, fee/slippage combined per side; final holdings marked to close. Benchmark excludes fees."}


def forecast(df, model_name="random_forest"):
    if model_name == "lstm":
        from app.analytics.lstm import lstm_forecast
        return lstm_forecast(df)
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import LinearRegression
    from sklearn.metrics import mean_absolute_error, mean_squared_error
    c=df.close.reset_index(drop=True)
    if len(c)<100:
        raise ValueError("Need at least 100 daily closes for chronological evaluation")
    # Forecast next-day percentage return from features available at the close.
    r=c.pct_change()
    X=pd.DataFrame({"r1":r,"r5":c.pct_change(5),"r10":c.pct_change(10),"sma_ratio":c/c.rolling(20).mean()-1,"vol20":r.rolling(20).std()})
    target=r.shift(-1)
    data=X.assign(y=target, current=c, actual=c.shift(-1)).dropna()
    split=int(len(data)*.8)
    train,test=data.iloc[:split],data.iloc[split:]
    if model_name=="linear":
        model=LinearRegression()
    elif model_name=="random_forest":
        model=RandomForestRegressor(n_estimators=100,max_depth=5,min_samples_leaf=5,random_state=42,n_jobs=1)
    elif model_name=="xgboost":
        try:
            from xgboost import XGBRegressor
        except ImportError as exc:
            raise ValueError("XGBoost optional dependency not installed") from exc
        model=XGBRegressor(n_estimators=100,max_depth=3,learning_rate=.05,random_state=42,n_jobs=1)
    else:
        raise ValueError("Unsupported model")
    model.fit(train[X.columns],train.y)
    preds=np.maximum(0,test.current.to_numpy()*(1+model.predict(test[X.columns])))
    actual=test.actual.to_numpy()
    errors=actual-preds
    model.fit(data[X.columns],data.y)
    next_price=max(0,float(c.iloc[-1]*(1+model.predict(X.iloc[[-1]])[0])))
    q=float(np.quantile(np.abs(errors),.9))
    importance=getattr(model,"feature_importances_",getattr(model,"coef_",None))
    return {"model":model_name,"train_count":len(train),"test_count":len(test),"last_date":df.date.iloc[-1],
            "last_close":finite(c.iloc[-1]),"next_session_price":finite(next_price),
            "mae":finite(mean_absolute_error(actual,preds)),"rmse":finite(np.sqrt(mean_squared_error(actual,preds))),
            "baseline_mae":finite(mean_absolute_error(actual,test.current)),
            "error_band":[finite(max(0,next_price-q)),finite(next_price+q)],
            "features":{k:finite(v) for k,v in zip(X.columns,importance)},
            "evaluation":[{"date":df.date.iloc[i+1],"actual":finite(a),"prediction":finite(p),"baseline":finite(b)} for i,a,p,b in zip(test.index,actual,preds,test.current)],
            "method":"Fixed chronological 80/20 holdout; next-session returns; persistence baseline. Final model refit on all labeled data after evaluation. Error band uses held-out absolute error percentile, not a guaranteed confidence interval."}
