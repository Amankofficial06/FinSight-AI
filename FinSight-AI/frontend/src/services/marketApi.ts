import type {
  StockSearchResponse,
  StockQuoteResponse,
  CompanyInfoResponse,
  HistoricalDataResponse,
  HistoricalPeriod,
} from '../types/market'


const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  'http://127.0.0.1:8000'
).replace(/\/+$/, '')


// Custom API Error

export class MarketApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'MarketApiError'
    this.status = status
  }
}


// Reusable API Request Function

async function fetchMarketData<T>(
  endpoint: string,
  signal?: AbortSignal,
): Promise<T> {

  const timeoutSignal = AbortSignal.timeout(20000)

  const requestSignal = signal
    ? AbortSignal.any([signal, timeoutSignal])
    : timeoutSignal

  const response = await fetch(
    `${API_BASE_URL}${endpoint}`,
    {
      method: 'GET',
      headers: {
        Accept: 'application/json',
      },
      signal: requestSignal,
      cache: 'no-store',
    },
  )

  if (!response.ok) {

    let message = `API request failed: ${response.status}`

    try {
      const errorData = await response.json()

      if (typeof errorData.detail === 'string') {
        message = errorData.detail
      }

    } catch {
      // Keep default error message
    }

    throw new MarketApiError(
      message,
      response.status,
    )
  }

  return response.json() as Promise<T>
}


// Stock Search

export function searchStocks(
  query: string,
  limit = 10,
  signal?: AbortSignal,
): Promise<StockSearchResponse> {

  const params = new URLSearchParams({
    q: query.trim(),
    limit: String(limit),
  })

  return fetchMarketData<StockSearchResponse>(
    `/api/market/search?${params.toString()}`,
    signal,
  )
}


// Stock Quote

export function getStockQuote(
  symbol: string,
  signal?: AbortSignal,
): Promise<StockQuoteResponse> {

  const encodedSymbol = encodeURIComponent(
    symbol.trim().toUpperCase(),
  )

  return fetchMarketData<StockQuoteResponse>(
    `/api/market/quote/${encodedSymbol}`,
    signal,
  )
}


// Company Information

export function getCompanyInfo(
  symbol: string,
  signal?: AbortSignal,
): Promise<CompanyInfoResponse> {

  const encodedSymbol = encodeURIComponent(
    symbol.trim().toUpperCase(),
  )

  return fetchMarketData<CompanyInfoResponse>(
    `/api/market/company/${encodedSymbol}`,
    signal,
  )
}


// Historical Market Data

export function getHistoricalData(
  symbol: string,
  period: HistoricalPeriod = '1mo',
  signal?: AbortSignal,
): Promise<HistoricalDataResponse> {

  const encodedSymbol = encodeURIComponent(
    symbol.trim().toUpperCase(),
  )

  const params = new URLSearchParams({
    period,
  })

  return fetchMarketData<HistoricalDataResponse>(
    `/api/market/history/${encodedSymbol}?${params.toString()}`,
    signal,
  )
}