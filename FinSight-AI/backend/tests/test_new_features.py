"""Deterministic fixture data, never used by the running application."""
from unittest.mock import patch
from datetime import date,timedelta
from io import BytesIO
import base64
import numpy as np
import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from app.main import app
from app.config import get_settings
from app.analytics.financial import frame,indicators,risk,backtest,forecast
from app.schemas.market import HistoricalDataResponse,HistoricalPrice,StockQuoteResponse
from app.services.research import retrieve,classify
from app.services.market_cache import CachedMarketService

client=TestClient(app)

@pytest.fixture
def history():
    records=[]
    for i in range(260):
        price=100+i*.1+np.sin(i/8)*3
        records.append(HistoricalPrice(date=str(date(2025,1,1)+timedelta(days=i)),open=price-.1,high=price+1,low=price-1,close=price,volume=1000+i))
    return HistoricalDataResponse(symbol="AAPL",source="Test fixture",period="1y",interval="1d",adjusted=False,count=len(records),data=records)

@pytest.fixture
def quote():
    return StockQuoteResponse(symbol="AAPL",name="Fixture",source="Test fixture",currency="USD",current_price=100,previous_close=95,market_time="2025-01-01T16:00:00Z")

@pytest.fixture
def accounts(tmp_path,monkeypatch):
    monkeypatch.setattr(get_settings(),"database_path",str(tmp_path/"test.sqlite3"))
    monkeypatch.setattr(get_settings(),"gemini_api_key","")
    def create(name):
        response=client.post("/api/auth/register",json={"username":name,"password":"secure-test-password"})
        assert response.status_code==201
        return {"Authorization":"Bearer "+response.json()["token"]}
    return create("alice"),create("bob")


def test_technical_indicators(history):
    df=frame(history.data)
    result=indicators(df)
    assert result[0]["sma20"] is None
    assert result[-1]["sma20"]==pytest.approx(df.close.iloc[-20:].mean(),abs=1e-6)
    assert 0<=result[-1]["rsi14"]<=100
    assert result[-1]["bb_upper"]>=result[-1]["sma20"]>=result[-1]["bb_lower"]


def test_risk_positive_finite(history):
    result=risk(frame(history.data))
    assert result["annual_volatility_pct"]>0
    assert result["max_drawdown_pct"]<=0
    assert result["observations"]==260


def test_flat_prices_no_division_by_zero(history):
    df=frame(history.data)
    df["close"]=100
    assert risk(df)["sharpe_zero_rf"] is None
    assert indicators(df)[-1]["rsi14"]==50


def test_backtest_has_no_early_signal(history):
    result=backtest(frame(history.data),fast=5,slow=20,fee_bps=10)
    assert all(p["strategy"]==10000 for p in result["curve"][:20])
    assert result["trades"]>0
    assert result["max_drawdown_pct"]<=0


def test_invalid_backtest(history):
    with pytest.raises(ValueError):
        backtest(frame(history.data),50,20)


@pytest.mark.parametrize("model",["linear","random_forest"])
def test_forecast_metrics_and_chronology(history,model):
    result=forecast(frame(history.data),model)
    assert result["train_count"]>result["test_count"]>0
    assert result["mae"]>=0 and result["baseline_mae"]>=0
    assert result["evaluation"][0]["date"]<result["evaluation"][-1]["date"]==history.data[-1].date
    assert result["error_band"][0]<=result["next_session_price"]<=result["error_band"][1]


def test_forecast_insufficient_data(history):
    with pytest.raises(ValueError):
        forecast(frame(history.data[:20]))


def test_analytics_endpoints(history):
    with patch("app.routers.analytics.service.get_historical_data",return_value=history):
        for url in ("/api/analytics/indicators/AAPL","/api/analytics/risk/AAPL","/api/analytics/forecast/AAPL?model=linear","/api/analytics/backtest/AAPL"):
            res=client.get(url)
            assert res.status_code==200,res.text
            assert res.json()["source"]=="Test fixture"


def test_comparison_normalizes(history):
    with patch("app.routers.analytics.service.get_historical_data",return_value=history):
        res=client.get("/api/analytics/compare?symbols=AAPL,MSFT")
        assert res.status_code==200,res.text
        assert res.json()["points"][0]["AAPL"]==res.json()["points"][0]["MSFT"]==100


def test_auth_and_isolation(accounts):
    alice,bob=accounts
    assert client.get("/api/auth/me",headers=alice).json()["username"]=="alice"
    assert client.get("/api/watchlist").status_code==401
    assert client.post("/api/auth/login",json={"username":"alice","password":"incorrect-password"}).status_code==401
    assert client.post("/api/auth/register",json={"username":"alice","password":"secure-test-password"}).status_code==409
    with patch("app.routers.workspace.quote",return_value=None):
        assert client.post("/api/watchlist",headers=alice,json={"symbol":"AAPL"}).status_code==200
        assert len(client.get("/api/watchlist",headers=alice).json())==1
        assert client.get("/api/watchlist",headers=bob).json()==[]
    assert client.post("/api/auth/logout",headers=alice).status_code==200
    assert client.get("/api/auth/me",headers=alice).status_code==401


def test_watch_alert(accounts,quote):
    alice,_=accounts
    with patch("app.routers.workspace.quote",return_value=quote.model_dump()):
        assert client.post("/api/watchlist",headers=alice,json={"symbol":"AAPL","target":95,"direction":"above"}).status_code==200
        assert client.get("/api/watchlist",headers=alice).json()[0]["triggered"] is True
        assert client.delete("/api/watchlist/AAPL",headers=alice).status_code==200
        assert client.get("/api/watchlist",headers=alice).json()==[]


def test_portfolio_pnl_currency_isolation(accounts,quote):
    alice,bob=accounts
    for currency in ("USD","INR"):
        assert client.post("/api/portfolio",headers=alice,json={"symbol":"AAPL","quantity":2,"cost":80,"currency":currency}).status_code==201
    with patch("app.routers.workspace.quote",return_value=quote.model_dump()):
        result=client.get("/api/portfolio",headers=alice).json()
        assert result["totals"]["USD"]["pnl"]==40
        assert result["totals"]["INR"]["unpriced"]==1
        assert result["holdings"][1]["pnl"] is None
        ident=result["holdings"][0]["id"]
        assert client.delete(f"/api/portfolio/{ident}",headers=bob).status_code==404
        assert client.delete(f"/api/portfolio/{ident}",headers=alice).status_code==200


def test_portfolio_risk(accounts,quote,history):
    alice,_=accounts
    client.post("/api/portfolio",headers=alice,json={"symbol":"AAPL","quantity":2,"cost":80,"currency":"USD"})
    with patch("app.routers.workspace.quote",return_value=quote.model_dump()), patch("app.routers.workspace.service.get_historical_data",return_value=history):
        r=client.get("/api/portfolio/risk",headers=alice)
        assert r.status_code==200,r.text
        assert r.json()["groups"][0]["weights"]["AAPL"]==100


def test_paper_trade(accounts,quote):
    alice,bob=accounts
    with patch("app.routers.workspace.quote",return_value=quote.model_dump()):
        r=client.post("/api/paper/orders",headers=alice,json={"symbol":"AAPL","quantity":2,"side":"buy"})
        assert r.status_code==201,r.text
        assert r.json()["cash"]==99800
        assert client.post("/api/paper/orders",headers=alice,json={"symbol":"AAPL","quantity":3,"side":"sell"}).status_code==400
        assert client.post("/api/paper/orders",headers=alice,json={"symbol":"AAPL","quantity":100000,"side":"buy"}).status_code==400
        r=client.post("/api/paper/orders",headers=alice,json={"symbol":"AAPL","quantity":1,"side":"sell"})
        assert r.status_code==201,r.text
        assert r.json()["cash"]==99900
        assert client.get("/api/paper",headers=bob).json()["orders"]==[]


def test_document_retrieval_isolation(accounts):
    alice,bob=accounts
    body={"title":"Annual report","body":"Revenue increased due to growing cloud demand. Operating margin improved."}
    r=client.post("/api/documents",headers=alice,json=body)
    assert r.status_code==201
    ident=r.json()["id"]
    r=client.post("/api/assistant",headers=alice,json={"question":"What happened to revenue?"})
    assert r.status_code==200 and "Revenue increased" in r.json()["answer"]
    assert client.get("/api/documents",headers=bob).json()==[]
    assert client.delete(f"/api/documents/{ident}",headers=bob).status_code==404
    r=client.post("/api/assistant",headers=bob,json={"question":"What happened to revenue?"})
    assert r.json()["sources"]==[]


def test_gemini_requires_key(accounts):
    alice,_=accounts
    response=client.post("/api/assistant",headers=alice,json={"question":"How is revenue?","use_gemini":True})
    assert response.status_code==400


def test_invalid_and_scanned_pdf(accounts):
    alice,_=accounts
    assert client.post("/api/documents/pdf",headers=alice,json={"title":"bad","content_base64":"aaaa"}).status_code==400
    writer=PdfWriter()
    writer.add_blank_page(width=100,height=100)
    stream=BytesIO()
    writer.write(stream)
    r=client.post("/api/documents/pdf",headers=alice,json={"title":"blank","content_base64":base64.b64encode(stream.getvalue()).decode()})
    assert r.status_code==400


def test_retrieval_and_sentiment():
    assert classify("profit gains")=="positive"
    assert classify("losses and downgrade")=="negative"
    assert retrieve("cloud revenue",[{"id":1,"title":"Report","body":"Revenue from cloud services increased."}])[0]["document_id"]==1
    assert retrieve("ocean",[{"id":1,"title":"Report","body":"Revenue from cloud services increased."}])==[]


def test_cache_copy_and_hit(quote):
    service=CachedMarketService()
    with patch("app.services.yahoo_finance.YahooFinanceService.get_stock_quote",return_value=quote) as provider:
        service.get_stock_quote("AAPL").name="modified"
        assert service.get_stock_quote("AAPL").name=="Fixture"
        assert provider.call_count==1


def test_text_pdf_import(accounts):
    from pathlib import Path
    alice,_=accounts
    raw=(Path(__file__).parent/"fixtures"/"test-report.pdf").read_bytes()
    response=client.post("/api/documents/pdf",headers=alice,json={"title":"Test PDF","content_base64":base64.b64encode(raw).decode()})
    assert response.status_code==201,response.text
    result=client.post("/api/assistant",headers=alice,json={"question":"How did cloud revenue change?"})
    assert "cloud revenue grew" in result.json()["answer"]
