import { useState } from 'react'
import { NavLink, useNavigate, useLocation } from 'react-router-dom'
import { Menu, X, Plus, BarChart3, History, GitCompare, Edit3, ClipboardList, Settings, LogOut } from 'lucide-react'
import { useRole } from '../../context/RoleContext'
import ThemeToggle from '../ui/ThemeToggle'

const NAV = [
  { to: '/enquiry',   label: 'New Enquiry', icon: Plus },
  { to: '/results',   label: 'Results',     icon: BarChart3 },
  { to: '/history',   label: 'History',     icon: History },
  { to: '/analogues', label: 'Analogues',   icon: GitCompare },
  { to: '/override',  label: 'Override',    icon: Edit3 },
  { to: '/audit',     label: 'Audit Log',   icon: ClipboardList },
]

const PAGE_LABELS = {
  '/enquiry':   'New Enquiry',
  '/results':   'Results',
  '/history':   'History',
  '/analogues': 'Analogues',
  '/override':  'Override',
  '/audit':     'Audit Log',
  '/admin':     'Admin',
}

export default function TopBar() {
  const { role, clearRole } = useRole()
  const navigate = useNavigate()
  const location = useLocation()
  const [open, setOpen] = useState(false)

  const links = role === 'admin'
    ? [...NAV, { to: '/admin', label: 'Admin', icon: Settings }]
    : NAV

  const currentLabel = PAGE_LABELS[location.pathname] || 'IDSS'

  return (
    <>
      <header className="sticky top-0 z-40 flex items-center justify-between px-4 py-3
        bg-light-surface/90 dark:bg-dark-surface/90 backdrop-blur
        border-b border-light-border dark:border-dark-border md:hidden">

        <div className="flex items-center gap-3">
          <button onClick={() => setOpen(true)} className="p-1 text-gray-400 hover:text-green transition-colors">
            <Menu size={20} />
          </button>
          <div>
            <div className="font-mono text-xs text-gray-400 uppercase tracking-wider">IDSS</div>
            <div className="font-display font-bold text-sm text-dark-bg dark:text-gray-50">{currentLabel}</div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {role && (
            <span className="font-mono text-xs px-2 py-0.5 rounded bg-green-dim text-green uppercase">
              {role}
            </span>
          )}
          <ThemeToggle />
        </div>
      </header>

      {/* Mobile drawer */}
      {open && (
        <div className="fixed inset-0 z-50 md:hidden">
          <div className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} />
          <aside className="absolute left-0 top-0 bottom-0 w-64 bg-light-surface dark:bg-dark-surface
            border-r border-light-border dark:border-dark-border flex flex-col">

            <div className="flex items-center justify-between p-4 border-b border-light-border dark:border-dark-border">
              <div className="font-display font-extrabold text-lg text-dark-bg dark:text-gray-50">
                <span className="text-green">e</span>norise IDSS
              </div>
              <button onClick={() => setOpen(false)} className="text-gray-400 hover:text-green transition-colors">
                <X size={18} />
              </button>
            </div>

            <nav className="flex-1 p-3 space-y-0.5 overflow-y-auto">
              {links.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  onClick={() => setOpen(false)}
                  className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
                >
                  <Icon size={16} />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>

            <div className="p-3 border-t border-light-border dark:border-dark-border space-y-2">
              <button
                onClick={() => { clearRole(); navigate('/'); setOpen(false) }}
                className="btn-ghost w-full flex items-center gap-2 justify-center"
              >
                <LogOut size={13} />
                <span>Switch Role</span>
              </button>
            </div>
          </aside>
        </div>
      )}
    </>
  )
}
