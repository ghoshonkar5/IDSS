import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Users, Settings, BarChart3, Cpu } from 'lucide-react'
import { useRole } from '../context/RoleContext'
import ThemeToggle from '../components/ui/ThemeToggle'

const ROLES = [
  {
    key: 'sales',
    label: 'Sales',
    icon: Users,
    desc: 'Submit enquiries\nView predictions',
    perms: ['New enquiry submission', 'P50 cost summary', 'Risk label view'],
    accent: '#8DC63F',
  },
  {
    key: 'engineering',
    label: 'Engineering',
    icon: Cpu,
    desc: 'Full SHAP analysis\nAll model outputs',
    perms: ['Full cost breakdown', 'SHAP waterfall chart', 'Analogues table'],
    accent: '#60A5FA',
  },
  {
    key: 'management',
    label: 'Management',
    icon: BarChart3,
    desc: 'Top-level insights\nRead-only access',
    perms: ['P50 margin + cost', 'Top 3 SHAP drivers', 'Full audit log'],
    accent: '#F0A500',
  },
  {
    key: 'admin',
    label: 'Admin',
    icon: Settings,
    desc: 'Full system access\nModel monitoring',
    perms: ['Raw SHAP + metadata', 'Model alerts panel', 'FAISS index control'],
    accent: '#F87171',
  },
]

const containerVariants = {
  hidden: {},
  show: { transition: { staggerChildren: 0.08 } },
}
const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  show:   { opacity: 1, y: 0, transition: { duration: 0.5, ease: [0.22, 1, 0.36, 1] } },
}

export default function RoleSelector() {
  const [selected, setSelected] = useState(null)
  const [entering, setEntering] = useState(false)
  const { selectRole } = useRole()
  const navigate = useNavigate()

  const handleEnter = () => {
    if (!selected || entering) return
    setEntering(true)
    selectRole(selected)
    setTimeout(() => navigate('/enquiry'), 400)
  }

  return (
    <div className="min-h-screen bg-light-bg dark:bg-dark-bg flex flex-col items-center justify-center p-4 sm:p-6 relative overflow-hidden">

      {/* Grid background */}
      <div className="grid-bg" />

      {/* Corner accents */}
      <div className="fixed top-0 left-0 w-32 sm:w-48 h-32 sm:h-48 border-t border-l border-green/40 pointer-events-none" />
      <div className="fixed bottom-0 right-0 w-32 sm:w-48 h-32 sm:h-48 border-b border-r border-green/40 pointer-events-none" />

      {/* Theme toggle */}
      <div className="fixed top-4 right-4 z-10">
        <ThemeToggle />
      </div>

      <div className="relative z-10 w-full max-w-4xl">

        {/* Status bar */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.1, duration: 0.6 }}
          className="flex items-center justify-center gap-4 mb-8 sm:mb-12"
        >
          <div className="flex items-center gap-2 font-mono text-xs text-gray-400 dark:text-gray-500 tracking-widest">
            <div className="status-dot" />
            <span>SYSTEM ONLINE</span>
            <span className="text-gray-600 dark:text-gray-700">·</span>
            <span>MODEL v1</span>
            <span className="text-gray-600 dark:text-gray-700 hidden sm:inline">·</span>
            <span className="hidden sm:inline">FAISS READY</span>
          </div>
        </motion.div>

        {/* Hero */}
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2, duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
          className="text-center mb-10 sm:mb-14"
        >
          {/* Enorise logo */}
          <div className="flex items-center justify-center gap-0 mb-4">
            <span className="font-display font-extrabold text-3xl sm:text-4xl tracking-tight text-dark-bg dark:text-gray-50 relative">
              <span className="relative">
                e
                <span className="absolute left-0 right-0 top-1/2 -translate-y-1 h-0.5 bg-green scale-x-50 -translate-x-1 origin-left" />
              </span>
            </span>
            <span className="font-display font-extrabold text-3xl sm:text-4xl tracking-tight text-dark-bg dark:text-gray-50">
              norise
            </span>
          </div>
          <div className="font-mono text-xs text-gray-400 dark:text-gray-600 tracking-widest uppercase mb-6">
            Simulate · Automate · Qualify
          </div>

          <h1 className="font-display font-extrabold text-4xl sm:text-5xl lg:text-6xl tracking-tight leading-tight text-dark-bg dark:text-gray-50 mb-3">
            Intelligent Decision<br />
            <span className="text-green">Support System</span>
          </h1>
          <p className="font-mono text-sm text-gray-400 dark:text-gray-500 tracking-wide">
            SELECT YOUR ACCESS LEVEL TO CONTINUE
          </p>
        </motion.div>

        {/* Role cards */}
        <motion.div
          variants={containerVariants}
          initial="hidden"
          animate="show"
          className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 mb-8"
        >
          {ROLES.map((r) => {
            const Icon = r.icon
            const isSelected = selected === r.key

            return (
              <motion.button
                key={r.key}
                variants={itemVariants}
                onClick={() => setSelected(r.key)}
                className={`
                  relative text-left rounded-2xl p-4 sm:p-5 border transition-all duration-250
                  outline-none focus:ring-2 focus:ring-green focus:ring-offset-2
                  overflow-hidden group cursor-pointer
                  ${isSelected
                    ? 'bg-green-dim border-green shadow-lg shadow-green/20 -translate-y-1'
                    : 'bg-light-surface dark:bg-dark-surface border-light-border dark:border-dark-border hover:border-green hover:bg-green-dim/50 hover:-translate-y-1 hover:shadow-lg hover:shadow-green/10'
                  }
                `}
                style={{ WebkitTapHighlightColor: 'transparent' }}
              >
                {/* Top accent line */}
                <div className={`absolute top-0 left-0 right-0 h-0.5 bg-green transition-transform duration-300 origin-left
                  ${isSelected ? 'scale-x-100' : 'scale-x-0 group-hover:scale-x-100'}`}
                />

                {/* Icon */}
                <div className={`
                  w-10 h-10 rounded-xl flex items-center justify-center mb-4
                  border transition-all duration-200
                  ${isSelected
                    ? 'bg-green-dim border-green text-green'
                    : 'bg-light-surface2 dark:bg-dark-surface2 border-light-border dark:border-dark-border text-gray-400 group-hover:border-green group-hover:text-green group-hover:bg-green-dim'
                  }
                `}>
                  <Icon size={18} />
                </div>

                {/* Label */}
                <div className="font-display font-bold text-sm sm:text-base mb-1 text-dark-bg dark:text-gray-50">
                  {r.label}
                </div>
                <div className={`font-mono text-xs leading-relaxed whitespace-pre-line transition-colors duration-200
                  ${isSelected ? 'text-gray-400 dark:text-gray-400' : 'text-gray-400 dark:text-gray-600'}`}
                >
                  {r.desc}
                </div>

                {/* Permissions list */}
                <div className="mt-3 pt-3 border-t border-light-border dark:border-dark-border space-y-1.5">
                  {r.perms.map((p) => (
                    <div key={p} className="flex items-center gap-1.5">
                      <div className={`w-1 h-1 rounded-full flex-shrink-0 transition-opacity duration-200 bg-green
                        ${isSelected ? 'opacity-100' : 'opacity-40 group-hover:opacity-100'}`}
                      />
                      <span className={`font-mono text-xs transition-colors duration-200
                        ${isSelected ? 'text-gray-300 dark:text-gray-400' : 'text-gray-400 dark:text-gray-600'}`}
                      >
                        {p}
                      </span>
                    </div>
                  ))}
                </div>
              </motion.button>
            )
          })}
        </motion.div>

        {/* CTA */}
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.65, duration: 0.5 }}
          className="text-center"
        >
          {selected && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="font-mono text-xs text-green tracking-widest uppercase mb-3"
            >
              // {ROLES.find(r => r.key === selected)?.label} Access Selected
            </motion.div>
          )}

          <button
            onClick={handleEnter}
            disabled={!selected}
            className="btn-primary px-10 py-3 text-base"
          >
            {entering ? 'Initialising...' : 'Enter System'}
          </button>

          <div className={`font-mono text-xs text-gray-400 dark:text-gray-600 mt-3 transition-opacity duration-300
            ${selected ? 'opacity-0' : 'opacity-100'}`}
          >
            ← Select a role above
          </div>
        </motion.div>
      </div>

      {/* Footer */}
      <div className="fixed bottom-4 left-1/2 -translate-x-1/2 font-mono text-xs text-gray-500 dark:text-gray-700 tracking-widest uppercase whitespace-nowrap">
        IDSS v1.0 · Internal Use Only · Enorise
      </div>
    </div>
  )
}
