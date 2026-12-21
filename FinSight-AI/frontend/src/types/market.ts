// Stock Search API

export interface StockSearchResult {
  symbol: string
  name: string
  exchange: string | null
  exchange_code: string | null
  quote_type: string
  sector: string | null
  industry: string | null
}

export interface StockSearchResponse {
  query: string
  source: string
  count: number
  results: StockSearchResult[]
}


// Stock Quote API

export interface StockQuoteResponse {
  symbol: string
  name: string
  source: string
  currency: string | null
  exchange: string | null
  market_state: string | null
  market_time: string | null

  current_price: number
  previous_close: number | null
  price_change: number | null
  change_percent: number | null

  open: number | null
  day_high: number | null
  day_low: number | null

  volume: number | null
  market_cap: number | null

  fifty_two_week_high: number | null
  fifty_two_week_low: number | null
}


// Company Information API

export interface CompanyInfoResponse {
  symbol: string
  name: string
  source: string

  description: string | null
  sector: string | null
  industry: string | null
  website: string | null

  city: string | null
  state: string | null
  country: string | null
  employees: number | null

  exchange: string | null
  currency: string | null
  quote_type: string | null

  market_cap: number | null
  trailing_pe: number | null
  forward_pe: number | null
  dividend_yield_percent: number | null
}


// Historical Market Data API

export interface HistoricalPrice {
  date: string
  open: number
  high: number
  low: number
  close: number
  volume: number
}

export interface HistoricalDataResponse {
  symbol: string
  period: string
  interval: string
  source: string
  adjusted: boolean
  count: number
  data: HistoricalPrice[]
}


// Supported Historical Periods

export type HistoricalPeriod =
  | '5d'
  | '1mo'
  | '3mo'
  | '6mo'
  | '1y'
  | '2y'
  | '5y'
  | 'max'