import Sidebar from './Sidebar'
import TopBar from './TopBar'

export default function AppLayout({ children }) {
  return (
    <div className="flex h-screen overflow-hidden bg-light-bg dark:bg-dark-bg">
      {/* Sidebar — desktop only */}
      <div className="hidden md:flex">
        <Sidebar />
      </div>

      {/* Main content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* TopBar — mobile only */}
        <TopBar />

        <main className="flex-1 overflow-y-auto relative">
          <div className="grid-bg" />
          <div className="relative z-10 p-4 sm:p-6 lg:p-8 max-w-7xl mx-auto">
            {children}
          </div>
        </main>
      </div>
    </div>
  )
}
