import { Outlet } from 'react-router-dom'
import Sidebar from './Sidebar'
import Header from './Header'

export default function MainLayout() {
  return (
    <div className="min-h-screen flex bg-slate-950 text-white">

      <Sidebar />

      <div className="flex min-w-0 flex-1 flex-col">

        <Header />

        <main className="flex-1 p-3 sm:p-6 lg:p-8">
          <Outlet />
          <footer className="mt-8 text-xs text-slate-400 border-t border-slate-800 pt-4">Educational financial research only. Not investment advice. Market prices may be delayed.</footer>
        </main>

      </div>

    </div>
  )
}