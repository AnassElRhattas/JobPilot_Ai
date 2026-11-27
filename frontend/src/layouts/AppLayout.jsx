import { Outlet, NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  Briefcase,
  Mail,
  Send,
  Settings,
  Plug,
  Bot,
  Zap,
} from 'lucide-react'
import clsx from 'clsx'

const navItems = [
  { to: '/dashboard',    label: 'Dashboard',      icon: LayoutDashboard },
  { to: '/jobs',         label: 'Offres',          icon: Briefcase },
  { to: '/emails',       label: 'Emails',          icon: Mail },
  { to: '/applications', label: 'Candidatures',    icon: Send },
  { to: '/sources',      label: 'Sources',         icon: Plug },
  { to: '/settings',     label: 'Paramètres',      icon: Settings },
]

export default function AppLayout() {
  return (
    <div className="flex h-screen bg-gray-50 overflow-hidden">
      {/* ── Sidebar ─────────────────────────────── */}
      <aside className="w-64 flex-shrink-0 bg-white border-r border-gray-200 flex flex-col">
        {/* Logo */}
        <div className="p-6 border-b border-gray-200">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-brand-600 rounded-lg flex items-center justify-center">
              <Bot className="w-5 h-5 text-white" />
            </div>
            <div>
              <p className="text-sm font-bold text-gray-900">JobPilot AI</p>
              <p className="text-xs text-gray-500">Agent de stages</p>
            </div>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 py-4 overflow-y-auto">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                clsx(
                  'flex items-center gap-3 px-6 py-2.5 text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-brand-50 text-brand-700 border-r-2 border-brand-600'
                    : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                )
              }
            >
              <Icon className="w-4 h-4 flex-shrink-0" />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Footer */}
        <div className="p-4 border-t border-gray-200">
          <div className="flex items-center gap-2 text-xs text-gray-400">
            <Zap className="w-3 h-3 text-green-500" />
            Agent actif
          </div>
        </div>
      </aside>

      {/* ── Main content ────────────────────────── */}
      <main className="flex-1 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  )
}
