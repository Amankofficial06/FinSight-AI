from app.services.market_cache import CachedMarketService
from fastapi import APIRouter, HTTPException, Query

from app.schemas.market import (
    HistoricalDataResponse,
    StockSearchResponse,
    StockQuoteResponse,
    CompanyInfoResponse,
)

from app.services.yahoo_finance import (
    MarketDataError,
)


router = APIRouter(
    prefix="/api/market",
    tags=["Market Data"],
)

market_service = CachedMarketService()


# Historical Stock Data API

@router.get(
    "/history/{symbol}",
    response_model=HistoricalDataResponse,
)
def get_stock_history(
    symbol: str,
    period: str = Query(
        default="1mo",
        description="Historical data period",
    ),
):
    try:
        return market_service.get_historical_data(
            symbol=symbol,
            period=period,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except MarketDataError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


# Stock Search API

@router.get(
    "/search",
    response_model=StockSearchResponse,
)
def search_stocks(
    q: str = Query(
        ...,
        min_length=1,
        max_length=100,
        description="Company name or stock symbol",
    ),
    limit: int = Query(
        default=10,
        ge=1,
        le=20,
        description="Maximum number of results",
    ),
):
    try:
        return market_service.search_stocks(
            query=q,
            limit=limit,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except MarketDataError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


# Stock Quote API

@router.get(
    "/quote/{symbol}",
    response_model=StockQuoteResponse,
)
def get_stock_quote(symbol: str):

    try:
        return market_service.get_stock_quote(
            symbol=symbol,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except MarketDataError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


# Company Information API

@router.get(
    "/company/{symbol}",
    response_model=CompanyInfoResponse,
)
def get_company_info(symbol: str):

    try:
        return market_service.get_company_info(
            symbol=symbol,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except MarketDataError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc