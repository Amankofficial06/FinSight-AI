from pydantic import BaseModel


class HistoricalPrice(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int


class HistoricalDataResponse(BaseModel):
    symbol: str
    period: str
    interval: str
    source: str
    adjusted: bool
    count: int
    data: list[HistoricalPrice]


class StockSearchResult(BaseModel):
    symbol: str
    name: str
    exchange: str | None = None
    exchange_code: str | None = None
    quote_type: str
    sector: str | None = None
    industry: str | None = None


class StockSearchResponse(BaseModel):
    query: str
    source: str
    count: int
    results: list[StockSearchResult]


class StockQuoteResponse(BaseModel):
    symbol: str
    name: str
    source: str

    currency: str | None = None
    exchange: str | None = None
    market_state: str | None = None
    market_time: str | None = None

    current_price: float
    previous_close: float | None = None
    price_change: float | None = None
    change_percent: float | None = None

    open: float | None = None
    day_high: float | None = None
    day_low: float | None = None

    volume: int | None = None
    market_cap: int | None = None

    fifty_two_week_high: float | None = None
    fifty_two_week_low: float | None = None


class CompanyInfoResponse(BaseModel):
    symbol: str
    name: str
    source: str

    description: str | None = None
    sector: str | None = None
    industry: str | None = None

    website: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None

    employees: int | None = None
    exchange: str | None = None
    currency: str | None = None
    quote_type: str | None = None

    market_cap: int | None = None
    trailing_pe: float | None = None
    forward_pe: float | None = None
    dividend_yield_percent: float | None = None