import {
  LayoutDashboard,
  ChartCandlestick,
  Bot,
  Brain,
  Newspaper,
  Wallet,
  GitCompare,
  Banknote,
  Star,
  ShieldCheck,
  Settings,
  TrendingUp,
} from 'lucide-react'

import { NavLink } from 'react-router-dom'

const navigation = [
  { name: 'Dashboard', path: '/', icon: LayoutDashboard },
  { name: 'Stock Analysis', path: '/stocks', icon: ChartCandlestick },
  { name: 'Compare & Screen', path: '/compare', icon: GitCompare },
  { name: 'AI Assistant', path: '/assistant', icon: Bot },
  { name: 'ML Predictions', path: '/predictions', icon: Brain },
  { name: 'Sentiment Analysis', path: '/sentiment', icon: Newspaper },
  { name: 'Portfolio', path: '/portfolio', icon: Wallet },
  { name: 'Paper Trading', path: '/paper', icon: Banknote },
  { name: 'Watchlist', path: '/watchlist', icon: Star },
  { name: 'Risk Analysis', path: '/risk', icon: ShieldCheck },
  { name: 'Settings', path: '/settings', icon: Settings },
]

export default function Sidebar() {
  return (
    <aside className="w-16 lg:w-60 shrink-0 border-r border-slate-800 bg-slate-900 min-h-screen flex flex-col">

      <div className="flex items-center gap-3 px-4 lg:px-6 py-7">
        <TrendingUp className="text-emerald-400" size={30} />

        <div className="hidden lg:block">
          <h1 className="text-xl font-bold text-emerald-400">
            FinSight AI
          </h1>
          <p className="text-xs text-slate-400">
            Financial Intelligence
          </p>
        </div>
      </div>

      <div className="px-2 lg:px-4 py-4">
        <p className="hidden lg:block px-3 mb-4 text-xs font-semibold tracking-widest text-slate-500">
          WORKSPACE
        </p>

        <nav className="space-y-2">
          {navigation.map((item) => (
            <NavLink
              key={item.path}
              title={item.name}
              aria-label={item.name}
              to={item.path}
              end={item.path === '/'}
              className={({ isActive }) =>
                `flex items-center justify-center lg:justify-start gap-3 rounded-lg px-3 py-3 text-sm transition-colors ${
                  isActive
                    ? 'bg-emerald-500/10 text-emerald-400'
                    : 'text-slate-400 hover:bg-slate-800 hover:text-white'
                }`
              }
            >
              <item.icon size={19} />
              <span className="hidden lg:inline">{item.name}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="hidden lg:block mt-auto border-t border-slate-800 p-5">
        <p className="text-xs text-slate-500">
          FinSight AI v1.0
        </p>
        <p className="mt-1 text-xs text-slate-500">
          Educational Platform
        </p>
      </div>

    </aside>
  )
}