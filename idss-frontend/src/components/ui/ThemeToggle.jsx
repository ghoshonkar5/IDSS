import { Sun, Moon } from 'lucide-react'
import { useTheme } from '../../context/ThemeContext'

export default function ThemeToggle({ className = '' }) {
  const { dark, toggle } = useTheme()

  return (
    <button
      onClick={toggle}
      className={`
        flex items-center gap-2 px-3 py-1.5 rounded-full
        border border-light-border2 dark:border-dark-border2
        bg-light-surface dark:bg-dark-surface
        font-mono text-xs text-gray-400 dark:text-gray-500
        hover:border-green hover:text-green
        transition-all duration-200
        ${className}
      `}
      aria-label="Toggle theme"
    >
      <span className="w-2 h-2 rounded-full bg-green flex-shrink-0" />
      {dark ? <Moon size={12} /> : <Sun size={12} />}
      <span>{dark ? 'Dark' : 'Light'}</span>
    </button>
  )
}
