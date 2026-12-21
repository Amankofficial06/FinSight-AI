import type { HealthResponse } from '../types/api'

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  'http://127.0.0.1:8000'
).replace(/\/+$/, '')

export async function getBackendHealth(): Promise<HealthResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/health`,
    {
      method: 'GET',
      headers: {
        Accept: 'application/json',
      },
      signal: AbortSignal.timeout(5000),
      cache: 'no-store',
    }
  )

  if (!response.ok) {
    throw new Error(`API Error: ${response.status}`)
  }

  const data: HealthResponse = await response.json()

  if (data.status !== 'ok') {
    throw new Error('Backend is unhealthy')
  }

  return data
}