import { useEffect, useState } from 'react'
import { getBackendHealth } from '../services/api'

import type {
  ConnectionStatus,
  HealthResponse,
} from '../types/api'

export default function useBackendHealth() {
  const [status, setStatus] =
    useState<ConnectionStatus>('connecting')

  const [health, setHealth] =
    useState<HealthResponse | null>(null)

  useEffect(() => {
    let active = true
    let timer: ReturnType<typeof setTimeout>

    async function checkHealth() {
      try {
        const data = await getBackendHealth()

        if (active) {
          setHealth(data)
          setStatus('connected')
        }
      } catch {
        if (active) {
          setHealth(null)
          setStatus('disconnected')
        }
      } finally {
        if (active) {
          timer = setTimeout(checkHealth, 10000)
        }
      }
    }

    void checkHealth()

    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [])

  return { status, health }
}