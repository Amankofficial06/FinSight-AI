from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services.yahoo_finance import YahooFinanceService


client = TestClient(app)


# Mock financial data for deterministic testing

MOCK_INFO = {
    "symbol": "AAPL",
    "longName": "Apple Inc.",
    "regularMarketPrice": 150.0,
    "previousClose": 145.0,
    "open": 146.0,
    "dayHigh": 152.0,
    "dayLow": 144.0,
    "volume": 1000000,
    "marketCap": 2000000000000,
    "currency": "USD",
    "fullExchangeName": "NasdaqGS",
    "marketState": "CLOSED",
    "regularMarketTime": 1700000000,
    "fiftyTwoWeekHigh": 180.0,
    "fiftyTwoWeekLow": 120.0,
    "sector": "Technology",
    "industry": "Consumer Electronics",
    "website": "https://www.apple.com",
    "city": "Cupertino",
    "state": "California",
    "country": "United States",
    "fullTimeEmployees": 150000,
    "longBusinessSummary": "Test company description.",
    "quoteType": "EQUITY",
    "trailingPE": 25.0,
    "forwardPE": 22.0,
    "dividendYield": 0.5,
}


# 1. Successful stock quote

def test_stock_quote_success():

    with patch(
        "app.services.yahoo_finance.yf.Ticker"
    ) as mock_ticker:

        mock_ticker.return_value.info = MOCK_INFO

        response = client.get(
            "/api/market/quote/AAPL"
        )

    assert response.status_code == 200

    data = response.json()

    assert data["symbol"] == "AAPL"
    assert data["name"] == "Apple Inc."
    assert data["current_price"] == 150.0
    assert data["currency"] == "USD"
    assert data["source"] == "Yahoo Finance"


# 2. Price change calculation

def test_price_change_calculation():

    with patch(
        "app.services.yahoo_finance.yf.Ticker"
    ) as mock_ticker:

        mock_ticker.return_value.info = MOCK_INFO

        result = YahooFinanceService().get_stock_quote(
            "AAPL"
        )

    assert result.price_change == 5.0
    assert result.change_percent == 3.4483


# 3. Negative price change

def test_negative_price_change():

    info = {
        **MOCK_INFO,
        "regularMarketPrice": 140.0,
    }

    with patch(
        "app.services.yahoo_finance.yf.Ticker"
    ) as mock_ticker:

        mock_ticker.return_value.info = info

        result = YahooFinanceService().get_stock_quote(
            "AAPL"
        )

    assert result.price_change == -5.0
    assert result.change_percent == -3.4483


# 4. Missing previous closing price

def test_missing_previous_close():

    info = {
        **MOCK_INFO,
        "previousClose": None,
    }

    with patch(
        "app.services.yahoo_finance.yf.Ticker"
    ) as mock_ticker:

        mock_ticker.return_value.info = info

        result = YahooFinanceService().get_stock_quote(
            "AAPL"
        )

    assert result.previous_close is None
    assert result.price_change is None
    assert result.change_percent is None


# 5. Prevent division by zero

def test_zero_previous_close():

    info = {
        **MOCK_INFO,
        "previousClose": 0,
    }

    with patch(
        "app.services.yahoo_finance.yf.Ticker"
    ) as mock_ticker:

        mock_ticker.return_value.info = info

        result = YahooFinanceService().get_stock_quote(
            "AAPL"
        )

    assert result.change_percent is None


# 6. Current price fallback

def test_current_price_fallback():

    info = {
        **MOCK_INFO,
        "regularMarketPrice": None,
        "currentPrice": 155.0,
    }

    with patch(
        "app.services.yahoo_finance.yf.Ticker"
    ) as mock_ticker:

        mock_ticker.return_value.info = info

        result = YahooFinanceService().get_stock_quote(
            "AAPL"
        )

    assert result.current_price == 155.0


# 7. Missing current price

def test_missing_current_price():

    info = {
        **MOCK_INFO,
        "regularMarketPrice": None,
        "currentPrice": None,
    }

    with patch(
        "app.services.yahoo_finance.yf.Ticker"
    ) as mock_ticker:

        mock_ticker.return_value.info = info

        response = client.get(
            "/api/market/quote/AAPL"
        )

    assert response.status_code == 502

    assert response.json()["detail"] == (
        "No stock price available for AAPL"
    )


# 8. UTC timestamp conversion

def test_market_timestamp_conversion():

    with patch(
        "app.services.yahoo_finance.yf.Ticker"
    ) as mock_ticker:

        mock_ticker.return_value.info = MOCK_INFO

        result = YahooFinanceService().get_stock_quote(
            "AAPL"
        )

    assert result.market_time == (
        "2023-11-14T22:13:20+00:00"
    )


# 9. Invalid stock quote symbol

def test_invalid_quote_symbol():

    response = client.get(
        "/api/market/quote/AAPL%21"
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "Invalid stock symbol"
    )


# 10. Stock quote provider failure

def test_quote_provider_failure():

    with patch(
        "app.services.yahoo_finance.yf.Ticker",
        side_effect=Exception("Provider unavailable"),
    ):

        response = client.get(
            "/api/market/quote/AAPL"
        )

    assert response.status_code == 502


# 11. Successful company information

def test_company_info_success():

    with patch(
        "app.services.yahoo_finance.yf.Ticker"
    ) as mock_ticker:

        mock_ticker.return_value.info = MOCK_INFO

        response = client.get(
            "/api/market/company/AAPL"
        )

    assert response.status_code == 200

    data = response.json()

    assert data["symbol"] == "AAPL"
    assert data["name"] == "Apple Inc."
    assert data["sector"] == "Technology"
    assert data["industry"] == "Consumer Electronics"
    assert data["employees"] == 150000
    assert data["trailing_pe"] == 25.0
    assert data["forward_pe"] == 22.0
    assert data["dividend_yield_percent"] == 0.5


# 12. Missing optional company information

def test_company_missing_optional_fields():

    info = {
        "symbol": "AAPL",
        "longName": "Apple Inc.",
    }

    with patch(
        "app.services.yahoo_finance.yf.Ticker"
    ) as mock_ticker:

        mock_ticker.return_value.info = info

        response = client.get(
            "/api/market/company/AAPL"
        )

    assert response.status_code == 200

    data = response.json()

    assert data["sector"] is None
    assert data["industry"] is None
    assert data["employees"] is None
    assert data["market_cap"] is None
    assert data["trailing_pe"] is None


# 13. Invalid company symbol

def test_invalid_company_symbol():

    response = client.get(
        "/api/market/company/AAPL%21"
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "Invalid stock symbol"
    )


# 14. Company information provider failure

def test_company_provider_failure():

    with patch(
        "app.services.yahoo_finance.yf.Ticker",
        side_effect=Exception("Provider unavailable"),
    ):

        response = client.get(
            "/api/market/company/AAPL"
        )

    assert response.status_code == 502


# 15. Empty provider response

def test_empty_provider_response():

    with patch(
        "app.services.yahoo_finance.yf.Ticker"
    ) as mock_ticker:

        mock_ticker.return_value.info = {}

        response = client.get(
            "/api/market/company/AAPL"
        )

    assert response.status_code == 502


# 16. Invalid financial values

def test_invalid_financial_values():

    service = YahooFinanceService()

    assert service._safe_float(float("nan")) is None
    assert service._safe_float(float("inf")) is None
    assert service._safe_float("invalid") is None
    assert service._safe_float(None) is None

    assert service._safe_int("invalid") is None
    assert service._safe_int(float("inf")) is None
    assert service._safe_int(None) is None


# 17. Symbol normalization

def test_quote_symbol_normalization():

    with patch(
        "app.services.yahoo_finance.yf.Ticker"
    ) as mock_ticker:

        mock_ticker.return_value.info = MOCK_INFO

        result = YahooFinanceService().get_stock_quote(
            " aapl "
        )

        mock_ticker.assert_called_once_with("AAPL")

    assert result.symbol == "AAPL"