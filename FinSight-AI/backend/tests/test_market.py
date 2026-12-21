from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.market import (
    HistoricalPrice,
    HistoricalDataResponse,
)
from app.services.yahoo_finance import (
    MarketDataError,
    YahooFinanceService,
)


client = TestClient(app)


def test_historical_data_success():

    mock_response = HistoricalDataResponse(
        symbol="AAPL",
        period="5d",
        interval="1d",
        source="Yahoo Finance",
        adjusted=False,
        count=1,
        data=[
            HistoricalPrice(
                date="2026-12-07",
                open=100.0,
                high=105.0,
                low=98.0,
                close=103.0,
                volume=1000000,
            )
        ],
    )

    with patch(
        "app.routers.market.market_service.get_historical_data",
        return_value=mock_response,
    ) as mock_service:

        response = client.get(
            "/api/market/history/AAPL?period=5d"
        )

        mock_service.assert_called_once_with(
            symbol="AAPL",
            period="5d",
        )

    assert response.status_code == 200

    data = response.json()

    assert data["symbol"] == "AAPL"
    assert data["period"] == "5d"
    assert data["count"] == 1
    assert data["source"] == "Yahoo Finance"
    assert data["data"][0]["close"] == 103.0


def test_invalid_period():

    response = client.get(
        "/api/market/history/AAPL?period=abc"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Invalid historical period"
    )


def test_invalid_symbol():

    response = client.get(
        "/api/market/history/AAPL%21?period=5d"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Invalid stock symbol"
    )


def test_provider_failure():

    with patch(
        "app.routers.market.market_service.get_historical_data",
        side_effect=MarketDataError(
            "Unable to retrieve data for AAPL"
        ),
    ):

        response = client.get(
            "/api/market/history/AAPL?period=5d"
        )

    assert response.status_code == 502


def test_symbol_normalization():

    service = YahooFinanceService()

    assert service.normalize_symbol(" aapl ") == "AAPL"
    assert service.normalize_symbol("reliance.ns") == "RELIANCE.NS"
    assert service.normalize_symbol("^nsei") == "^NSEI"