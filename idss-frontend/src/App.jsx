import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { ThemeProvider } from './context/ThemeContext'
import { RoleProvider, useRole } from './context/RoleContext'
import AppLayout from './components/layout/AppLayout'
import RoleSelector from './pages/RoleSelector'
import NewEnquiry  from './pages/NewEnquiry'
import Results     from './pages/Results'
import History     from './pages/History'
import Analogues   from './pages/Analogues'
import Override    from './pages/Override'
import AuditLog    from './pages/AuditLog'
import Admin       from './pages/Admin'

// Route guard — redirects to / if no role selected
function Protected({ children, adminOnly = false }) {
  const { role } = useRole()
  if (!role) return <Navigate to="/" replace />
  if (adminOnly && role !== 'admin') return <Navigate to="/enquiry" replace />
  return children
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<RoleSelector />} />

      <Route path="/enquiry" element={
        <Protected><AppLayout><NewEnquiry /></AppLayout></Protected>
      } />
      <Route path="/results" element={
        <Protected><AppLayout><Results /></AppLayout></Protected>
      } />
      <Route path="/history" element={
        <Protected><AppLayout><History /></AppLayout></Protected>
      } />
      <Route path="/analogues" element={
        <Protected><AppLayout><Analogues /></AppLayout></Protected>
      } />
      <Route path="/override" element={
        <Protected><AppLayout><Override /></AppLayout></Protected>
      } />
      <Route path="/audit" element={
        <Protected><AppLayout><AuditLog /></AppLayout></Protected>
      } />
      <Route path="/admin" element={
        <Protected adminOnly><AppLayout><Admin /></AppLayout></Protected>
      } />

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <ThemeProvider>
      <RoleProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </RoleProvider>
    </ThemeProvider>
  )
}
