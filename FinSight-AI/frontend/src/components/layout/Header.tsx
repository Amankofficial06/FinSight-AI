import BackendStatus from '../common/BackendStatus'

export default function Header() {
  return (
    <header className="flex items-center justify-between border-b border-slate-800 bg-slate-900 px-3 sm:px-6 py-4 gap-3">

      <div>
        <h2 className="text-sm sm:text-lg font-semibold text-white">
          Financial intelligence
        </h2>

        <p className="text-xs text-slate-400">
          Market research workspace
        </p>
      </div>

      <BackendStatus />

    </header>
  )
}