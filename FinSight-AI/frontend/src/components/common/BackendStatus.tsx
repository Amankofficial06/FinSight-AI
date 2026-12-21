import {
  CheckCircle2,
  XCircle,
  LoaderCircle,
} from 'lucide-react'

import useBackendHealth from '../../hooks/useBackendHealth'

export default function BackendStatus() {
  const { status, health } = useBackendHealth()

  if (status === 'connecting') {
    return (
      <div className="flex items-center gap-2 rounded-full border border-yellow-500/30 bg-yellow-500/10 px-3 py-2">

        <LoaderCircle
          size={16}
          className="animate-spin text-yellow-400"
        />

        <span className="text-xs text-yellow-400">
          Connecting...
        </span>

      </div>
    )
  }

  if (status === 'connected') {
    return (
      <div
        title={`API Version: ${health?.version ?? 'Unknown'}`}
        className="flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-2"
      >

        <CheckCircle2
          size={16}
          className="text-emerald-400"
        />

        <span className="text-xs text-emerald-400">
          Backend Connected
        </span>

      </div>
    )
  }

  return (
    <div className="flex items-center gap-2 rounded-full border border-red-500/30 bg-red-500/10 px-3 py-2">

      <XCircle
        size={16}
        className="text-red-400"
      />

      <span className="text-xs text-red-400">
        Backend Disconnected
      </span>

    </div>
  )
}