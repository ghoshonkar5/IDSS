/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: {
        display: ['Syne', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
        body: ['Syne', 'sans-serif'],
      },
      colors: {
        green: {
          DEFAULT: '#8DC63F',
          dim: 'rgba(141,198,63,0.12)',
          glow: 'rgba(141,198,63,0.25)',
          dark: '#5E8A1A',
        },
        dark: {
          bg:       '#0A0C10',
          surface:  '#12151C',
          surface2: '#1A1E27',
          border:   '#252A36',
          border2:  '#2E3545',
        },
        light: {
          bg:       '#F2F4F0',
          surface:  '#FFFFFF',
          surface2: '#F7F9F5',
          border:   '#DDE2D4',
          border2:  '#CDD5C2',
        },
      },
      animation: {
        'fade-up':   'fadeUp 0.6s ease forwards',
        'pulse-dot': 'pulseDot 2s infinite',
      },
      keyframes: {
        fadeUp: {
          from: { opacity: '0', transform: 'translateY(16px)' },
          to:   { opacity: '1', transform: 'translateY(0)' },
        },
        pulseDot: {
          '0%,100%': { opacity: '1' },
          '50%':     { opacity: '0.3' },
        },
      },
    },
  },
  plugins: [],
}
