from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services.yahoo_finance import YahooFinanceService


client = TestClient(app)


# Mock provider data for automated testing
MOCK_QUOTES = [
    {
        "symbol": "AAPL",
        "longname": "Apple Inc.",
        "shortname": "Apple Inc.",
        "quoteType": "EQUITY",
        "exchange": "NMS",
        "exchDisp": "NASDAQ",
        "sector": "Technology",
        "industry": "Consumer Electronics",
    },
    {
        "symbol": "SAAPL=F",
        "longname": "Apple Stock Futures",
        "quoteType": "FUTURE",
        "exchange": "CME",
    },
    {
        "symbol": "AAPL",
        "longname": "Apple Inc.",
        "quoteType": "EQUITY",
    },
    {
        "symbol": "APLE",
        "longname": "Apple Hospitality REIT",
        "quoteType": "EQUITY",
        "exchange": "NYQ",
        "exchDisp": "NYSE",
    },
]


# Test 1: Successful search API
def test_stock_search_success():

    with patch(
        "app.services.yahoo_finance.yf.Search"
    ) as mock_search:

        mock_search.return_value.quotes = MOCK_QUOTES

        response = client.get(
            "/api/market/search?q=Apple&limit=5"
        )

    assert response.status_code == 200

    data = response.json()

    assert data["query"] == "Apple"
    assert data["source"] == "Yahoo Finance"
    assert data["count"] == 2
    assert data["results"][0]["symbol"] == "AAPL"


# Test 2: Exclude futures contracts
def test_search_filters_futures():

    with patch(
        "app.services.yahoo_finance.yf.Search"
    ) as mock_search:

        mock_search.return_value.quotes = MOCK_QUOTES

        result = YahooFinanceService().search_stocks(
            "Apple", 5
        )

    symbols = [item.symbol for item in result.results]

    assert "AAPL" in symbols
    assert "SAAPL=F" not in symbols


# Test 3: Remove duplicate symbols
def test_search_removes_duplicates():

    with patch(
        "app.services.yahoo_finance.yf.Search"
    ) as mock_search:

        mock_search.return_value.quotes = MOCK_QUOTES

        result = YahooFinanceService().search_stocks(
            "Apple", 5
        )

    symbols = [item.symbol for item in result.results]

    assert len(symbols) == len(set(symbols))
    assert symbols.count("AAPL") == 1


# Test 4: Respect result limit
def test_search_result_limit():

    with patch(
        "app.services.yahoo_finance.yf.Search"
    ) as mock_search:

        mock_search.return_value.quotes = MOCK_QUOTES

        result = YahooFinanceService().search_stocks(
            "Apple", 1
        )

    assert result.count == 1
    assert len(result.results) == 1


# Test 5: Empty search query
def test_search_empty_query():

    response = client.get(
        "/api/market/search?q="
    )

    assert response.status_code == 422


# Test 6: Missing search query
def test_search_missing_query():

    response = client.get(
        "/api/market/search"
    )

    assert response.status_code == 422


# Test 7: Whitespace-only query
def test_search_whitespace_query():

    response = client.get(
        "/api/market/search",
        params={"q": "   "},
    )

    assert response.status_code == 400


# Test 8: Invalid search limit
def test_search_invalid_limit():

    response = client.get(
        "/api/market/search?q=Apple&limit=50"
    )

    assert response.status_code == 422


# Test 9: No matching stocks
def test_search_no_results():

    with patch(
        "app.services.yahoo_finance.yf.Search"
    ) as mock_search:

        mock_search.return_value.quotes = []

        response = client.get(
            "/api/market/search?q=UnknownCompany"
        )

    assert response.status_code == 200

    data = response.json()

    assert data["count"] == 0
    assert data["results"] == []


# Test 10: External provider failure
def test_search_provider_failure():

    with patch(
        "app.services.yahoo_finance.yf.Search",
        side_effect=Exception("Provider unavailable"),
    ):

        response = client.get(
            "/api/market/search?q=Apple"
        )

    assert response.status_code == 502

    assert response.json()["detail"] == (
        "Unable to search financial instruments"
    )