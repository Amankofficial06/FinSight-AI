export interface HealthResponse {
  status: string
  app_name: string
  version: string
  environment: string
  timestamp: string
}

export type ConnectionStatus =
  | 'connecting'
  | 'connected'
  | 'disconnected'