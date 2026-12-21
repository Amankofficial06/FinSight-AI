from app.services.market_cache import CachedMarketService
import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, FiniteFloat
from typing import Literal
from app.services.storage import db, current_user, new_session, password_hash, check_password, bearer, token_hash
from app.services.yahoo_finance import MarketDataError

router=APIRouter(prefix="/api",tags=["Personal workspace"])
service=CachedMarketService()


class Credentials(BaseModel):
    username:str=Field(min_length=3,max_length=40)
    password:str=Field(min_length=8,max_length=128)


@router.post("/auth/register",status_code=201)
def register(body:Credentials):
    name=body.username.strip().lower()
    if not re.fullmatch(r"[a-z0-9_.-]{3,40}",name):
        raise HTTPException(400,"Username: 3–40 letters, numbers, dots, underscores or hyphens")
    digest=password_hash(body.password)
    try:
        with db() as conn:
            uid=conn.execute("INSERT INTO users(username,password) VALUES(?,?)",(name,digest)).lastrowid
            token=new_session(conn,uid)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409,"Username already exists") from exc
    return {"token":token,"username":name}


@router.post("/auth/login")
def login(body:Credentials):
    with db() as conn:
        row=conn.execute("SELECT * FROM users WHERE username=?",(body.username.strip().lower(),)).fetchone()
        if not row or not check_password(body.password,row["password"]):
            raise HTTPException(401,"Invalid username or password")
        return {"token":new_session(conn,row["id"]),"username":row["username"]}


@router.get("/auth/me")
def me(user=Depends(current_user)):
    return {"username":user["username"]}


@router.post("/auth/logout")
def logout(auth=Depends(bearer),user=Depends(current_user)):
    with db() as conn:
        conn.execute("DELETE FROM sessions WHERE user_id=? AND token=?",(user["id"],token_hash(auth.credentials)))
    return {"ok":True}


def symbol_value(symbol):
    try:
        return service.normalize_symbol(symbol)
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc


def quote(symbol):
    try:
        return service.get_stock_quote(symbol).model_dump()
    except (MarketDataError,ValueError):
        return None


def quote_map(symbols):
    symbols=list(dict.fromkeys(symbols))
    with ThreadPoolExecutor(max_workers=4) as pool:
        return dict(zip(symbols,pool.map(quote,symbols)))


class Watch(BaseModel):
    symbol:str
    target:FiniteFloat|None=Field(default=None,gt=0)
    direction:Literal["above","below"]="above"


@router.get("/watchlist")
def watchlist(user=Depends(current_user)):
    with db() as conn:
        rows=[dict(r) for r in conn.execute("SELECT symbol,target,direction FROM watchlist WHERE user_id=? ORDER BY symbol",(user["id"],))]
    quotes=quote_map(r["symbol"] for r in rows)
    for r in rows:
        q=quotes[r["symbol"]]; r["quote"]=q
        r["triggered"]=None if not q or r["target"] is None else (q["current_price"]>=r["target"] if r["direction"]=="above" else q["current_price"]<=r["target"])
    return rows


@router.post("/watchlist")
def add_watch(body:Watch,user=Depends(current_user)):
    symbol=symbol_value(body.symbol)
    with db() as conn:
        count=conn.execute("SELECT COUNT(*) FROM watchlist WHERE user_id=?",(user["id"],)).fetchone()[0]
        existing=conn.execute("SELECT 1 FROM watchlist WHERE user_id=? AND symbol=?",(user["id"],symbol)).fetchone()
        if count>=20 and not existing:
            raise HTTPException(400,"Watchlist limited to 20 symbols")
        conn.execute("INSERT INTO watchlist VALUES(?,?,?,?) ON CONFLICT(user_id,symbol) DO UPDATE SET target=excluded.target,direction=excluded.direction",
                     (user["id"],symbol,body.target,body.direction))
    return {"ok":True}


@router.delete("/watchlist/{symbol}")
def remove_watch(symbol:str,user=Depends(current_user)):
    with db() as conn:
        conn.execute("DELETE FROM watchlist WHERE user_id=? AND symbol=?",(user["id"],symbol_value(symbol)))
    return {"ok":True}


class Holding(BaseModel):
    symbol:str
    quantity:FiniteFloat=Field(gt=0,le=1e9)
    cost:FiniteFloat=Field(gt=0,le=1e12)
    currency:str=Field(pattern=r"^[A-Z]{3}$")


@router.post("/portfolio",status_code=201)
def add_holding(body:Holding,user=Depends(current_user)):
    symbol=symbol_value(body.symbol)
    with db() as conn:
        if conn.execute("SELECT COUNT(*) FROM holdings WHERE user_id=?",(user["id"],)).fetchone()[0]>=20:
            raise HTTPException(400,"Portfolio limited to 20 lots")
        conn.execute("INSERT INTO holdings(user_id,symbol,quantity,cost,currency) VALUES(?,?,?,?,?)",
                     (user["id"],symbol,body.quantity,body.cost,body.currency))
    return {"ok":True}


@router.delete("/portfolio/{lot_id}")
def remove_holding(lot_id:int,user=Depends(current_user)):
    with db() as conn:
        if not conn.execute("DELETE FROM holdings WHERE id=? AND user_id=?",(lot_id,user["id"])).rowcount:
            raise HTTPException(404,"Lot not found")
    return {"ok":True}


@router.get("/portfolio")
def portfolio(user=Depends(current_user)):
    with db() as conn:
        rows=[dict(r) for r in conn.execute("SELECT id,symbol,quantity,cost,currency FROM holdings WHERE user_id=? ORDER BY id",(user["id"],))]
    quotes=quote_map(r["symbol"] for r in rows)
    totals={}
    for row in rows:
        q=quotes[row["symbol"]]
        valid=q and q["currency"]==row["currency"]
        row["quote"]=q
        row["market_value"]=round(q["current_price"]*row["quantity"],2) if valid else None
        row["cost_basis"]=round(row["quantity"]*row["cost"],2)
        row["pnl"]=round(row["market_value"]-row["cost_basis"],2) if valid else None
        t=totals.setdefault(row["currency"],{"cost_basis":0,"priced_cost_basis":0,"market_value":0,"pnl":0,"unpriced":0})
        t["cost_basis"]+=row["cost_basis"]
        if valid:
            t["priced_cost_basis"]+=row["cost_basis"]; t["market_value"]+=row["market_value"]; t["pnl"]+=row["pnl"]
        else:
            t["unpriced"]+=1
    return {"holdings":rows,"totals":totals,"note":"Currency totals are separate. P&L and value include priced lots only; no FX conversion."}

@router.get("/portfolio/risk")
def portfolio_risk(user=Depends(current_user)):
    from app.analytics.financial import frame, finite
    import numpy as np
    import pandas as pd
    with db() as conn:
        lots=[dict(r) for r in conn.execute("SELECT symbol,quantity,currency FROM holdings WHERE user_id=?",(user["id"],))]
    if not lots:
        return {"groups":[],"note":"Add holdings first."}
    symbols=list(dict.fromkeys(l["symbol"] for l in lots))
    def load(s):
        try:
            return frame(service.get_historical_data(s,"1y").data).set_index("date").close
        except (MarketDataError,ValueError):
            return None
    with ThreadPoolExecutor(max_workers=4) as pool:
        histories=dict(zip(symbols,pool.map(load,symbols)))
    quotes=quote_map(symbols)
    groups=[]
    for currency in sorted(set(l["currency"] for l in lots)):
        quantities={}
        for h in lots:
            if h["currency"]==currency:
                quantities[h["symbol"]]=quantities.get(h["symbol"],0)+h["quantity"]
        missing=[s for s in quantities if histories[s] is None or not quotes[s] or quotes[s]["currency"]!=currency]
        if missing:
            groups.append({"currency":currency,"unavailable":missing})
            continue
        prices=pd.concat([histories[s].rename(s) for s in quantities],axis=1,join="inner").dropna()
        if len(prices)<20:
            groups.append({"currency":currency,"unavailable":list(quantities),"reason":"Need 20 overlapping dates"})
            continue
        value=prices.iloc[-1]*pd.Series(quantities)
        weights=value/value.sum()
        daily=prices.pct_change().dropna().dot(weights)
        curve=(1+daily).cumprod()
        vol=daily.std()
        groups.append({"currency":currency,"observations":len(daily),"weights":{k:finite(v*100) for k,v in weights.items()},
          "annual_volatility_pct":finite(vol*np.sqrt(252)*100),"daily_var95_pct":finite(max(0,-np.quantile(daily,.05))*100),
          "max_drawdown_pct":finite((curve/curve.cummax()-1).min()*100),"correlations":prices.pct_change().dropna().corr().map(finite).to_dict()})
    return {"groups":groups,"note":"Hypothetical fixed weights using current lot quantities and final common close; not historical account performance. Separate currencies, common daily dates, unadjusted prices."}


class PaperOrder(BaseModel):
    symbol:str
    side:Literal["buy","sell"]
    quantity:FiniteFloat=Field(gt=0,le=100000)


def init_paper(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS paper_accounts(user_id INTEGER NOT NULL,currency TEXT NOT NULL,cash REAL NOT NULL,PRIMARY KEY(user_id,currency))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS paper_positions(user_id INTEGER NOT NULL,currency TEXT NOT NULL,symbol TEXT NOT NULL,quantity REAL NOT NULL, PRIMARY KEY(user_id,currency,symbol))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS paper_orders(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,symbol TEXT NOT NULL,currency TEXT NOT NULL,side TEXT NOT NULL,quantity REAL NOT NULL,price REAL NOT NULL,market_time TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")


@router.post("/paper/orders",status_code=201)
def paper_order(body:PaperOrder,user=Depends(current_user)):
    sym=symbol_value(body.symbol)
    q=quote(sym)
    if not q or not q["currency"] or not q["market_time"] or q["current_price"]<=0:
        raise HTTPException(502,"A timestamped quote with known currency is required")
    if q["currency"] not in {"USD","INR"}:
        raise HTTPException(400,"Simulator supports INR and USD only")
    # Simulates execution at latest provider quote, which can be delayed or closed.
    currency=q["currency"]; price=q["current_price"]; qty=body.quantity
    uid=user["id"]
    with db() as conn:
        init_paper(conn)
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("INSERT OR IGNORE INTO paper_accounts VALUES(?,?,?)",(uid,currency,100000.0))
        cash=conn.execute("SELECT cash FROM paper_accounts WHERE user_id=? AND currency=?",(uid,currency)).fetchone()[0]
        position=conn.execute("SELECT quantity FROM paper_positions WHERE user_id=? AND currency=? AND symbol=?",(uid,currency,sym)).fetchone()
        held=position[0] if position else 0
        if body.side=="buy":
            if cash<price*qty:
                raise HTTPException(400,"Insufficient virtual cash")
            new_cash=cash-price*qty; new_qty=held+qty
        else:
            if qty>held:
                raise HTTPException(400,"Cannot sell more than simulated holdings")
            new_cash=cash+price*qty;new_qty=held-qty
        conn.execute("UPDATE paper_accounts SET cash=? WHERE user_id=? AND currency=?",(new_cash,uid,currency))
        conn.execute("INSERT INTO paper_positions VALUES(?,?,?,?) ON CONFLICT(user_id,currency,symbol) DO UPDATE SET quantity=excluded.quantity",(uid,currency,sym,new_qty))
        conn.execute("INSERT INTO paper_orders(user_id,symbol,currency,side,quantity,price,market_time) VALUES(?,?,?,?,?,?,?)",
                     (uid,sym,currency,body.side,qty,price,q["market_time"]))
    return {"symbol":sym,"currency":currency,"price":price,"market_time":q["market_time"],"cash":new_cash,"quantity":new_qty,"simulation":True}


@router.get("/paper")
def paper(user=Depends(current_user)):
    with db() as conn:
        init_paper(conn)
        accounts=[dict(x) for x in conn.execute("SELECT currency,cash FROM paper_accounts WHERE user_id=?",(user["id"],))]
        positions=[dict(x) for x in conn.execute("SELECT currency,symbol,quantity FROM paper_positions WHERE user_id=? AND quantity>0",(user["id"],))]
        orders=[dict(x) for x in conn.execute("SELECT symbol,currency,side,quantity,price,market_time,created_at FROM paper_orders WHERE user_id=? ORDER BY id DESC LIMIT 100",(user["id"],))]
    qs=quote_map(p["symbol"] for p in positions)
    for p in positions:
        q=qs[p["symbol"]]
        p["market_value"]=round(q["current_price"]*p["quantity"],2) if q and q["currency"]==p["currency"] else None
    return {"accounts":accounts,"positions":positions,"orders":orders,"note":"Virtual cash 100,000 per currency upon first order. No real orders, no fees, latest available quote execution (may be delayed or closed)."}
