import { NavLink, useNavigate } from 'react-router-dom'
import {
  Plus, BarChart3, History, GitCompare,
  Edit3, ClipboardList, Settings, LogOut, ChevronLeft, ChevronRight
} from 'lucide-react'
import { useState } from 'react'
import { useRole } from '../../context/RoleContext'
import ThemeToggle from '../ui/ThemeToggle'

const NAV = [
  { to: '/enquiry',  label: 'New Enquiry', icon: Plus },
  { to: '/results',  label: 'Results',     icon: BarChart3 },
  { to: '/history',  label: 'History',     icon: History },
  { to: '/analogues',label: 'Analogues',   icon: GitCompare },
  { to: '/override', label: 'Override',    icon: Edit3 },
  { to: '/audit',    label: 'Audit Log',   icon: ClipboardList },
]

const ROLE_COLORS = {
  sales:       'text-green bg-green-dim',
  engineering: 'text-blue-400 bg-blue-500/10',
  management:  'text-amber-400 bg-amber-500/10',
  admin:       'text-red-400 bg-red-500/10',
}

export default function Sidebar() {
  const { role, clearRole } = useRole()
  const navigate = useNavigate()
  const [collapsed, setCollapsed] = useState(false)

  const links = role === 'admin'
    ? [...NAV, { to: '/admin', label: 'Admin', icon: Settings }]
    : NAV

  const handleSwitchRole = () => {
    clearRole()
    navigate('/')
  }

  return (
    <aside className={`
      flex flex-col h-screen sticky top-0
      bg-light-surface dark:bg-dark-surface
      border-r border-light-border dark:border-dark-border
      transition-all duration-300 flex-shrink-0
      ${collapsed ? 'w-16' : 'w-56'}
    `}>
      {/* Logo */}
      <div className={`p-4 border-b border-light-border dark:border-dark-border ${collapsed ? 'flex justify-center' : ''}`}>
        {collapsed ? (
          <span className="font-display font-extrabold text-xl text-green">e</span>
        ) : (
          <div>
            <div className="font-mono text-xs tracking-widest text-gray-400 uppercase mb-1">
              ⚙ Intelligent Decision Support
            </div>
            <div className="font-display font-extrabold text-xl tracking-tight text-dark-bg dark:text-gray-50">
              <span className="text-green">e</span>norise IDSS
            </div>
          </div>
        )}
      </div>

      {/* Role badge */}
      {!collapsed && role && (
        <div className="px-4 pt-3 pb-1">
          <span className={`font-mono text-xs px-2 py-1 rounded-lg ${ROLE_COLORS[role] || 'badge-muted'} uppercase tracking-wider`}>
            {role}
          </span>
        </div>
      )}

      {/* Nav links */}
      <nav className="flex-1 p-2 space-y-0.5 overflow-y-auto mt-2">
        {links.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            title={collapsed ? label : undefined}
            className={({ isActive }) => `
              nav-item ${isActive ? 'active' : ''}
              ${collapsed ? 'justify-center px-0' : ''}
            `}
          >
            <Icon size={16} className="flex-shrink-0" />
            {!collapsed && <span>{label}</span>}
          </NavLink>
        ))}
      </nav>

      {/* Bottom controls */}
      <div className={`p-3 border-t border-light-border dark:border-dark-border space-y-2 ${collapsed ? 'flex flex-col items-center' : ''}`}>
        {!collapsed && <ThemeToggle className="w-full justify-center" />}

        <button
          onClick={handleSwitchRole}
          title={collapsed ? 'Switch Role' : undefined}
          className={`btn-ghost w-full flex items-center gap-2 ${collapsed ? 'justify-center px-0' : 'justify-center'}`}
        >
          <LogOut size={13} />
          {!collapsed && <span>Switch Role</span>}
        </button>

        {/* Collapse toggle — hidden on small screens */}
        <button
          onClick={() => setCollapsed(c => !c)}
          className="hidden md:flex btn-ghost w-full justify-center"
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? <ChevronRight size={13} /> : <ChevronLeft size={13} />}
        </button>

        {!collapsed && (
          <div className="font-mono text-xs text-center text-gray-600 dark:text-gray-700 pt-1">
            v1.0 · Internal
          </div>
        )}
      </div>
    </aside>
  )
}
