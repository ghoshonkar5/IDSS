import { createContext, useContext, useState, useEffect } from 'react'

const RoleContext = createContext(null)

const VALID_ROLES = ['sales', 'engineering', 'management', 'admin']

export function RoleProvider({ children }) {
  const [role, setRole] = useState(() => {
    // Check URL param first (for SharePoint iframe embed)
    const params = new URLSearchParams(window.location.search)
    const urlRole = params.get('role')?.toLowerCase()
    if (VALID_ROLES.includes(urlRole)) return urlRole
    // Then session storage
    return sessionStorage.getItem('idss-role') || null
  })

  const selectRole = (r) => {
    if (VALID_ROLES.includes(r)) {
      sessionStorage.setItem('idss-role', r)
      setRole(r)
    }
  }

  const clearRole = () => {
    sessionStorage.removeItem('idss-role')
    setRole(null)
  }

  const can = (permission) => {
    const perms = {
      sales:       ['submit', 'view_p50', 'view_risk_label'],
      engineering: ['submit', 'view_p50', 'view_full_cost', 'view_shap', 'view_analogues', 'view_cashflow', 'override', 'view_risk_label', 'view_risk_full'],
      management:  ['view_p50', 'view_margin', 'view_top3_shap', 'view_risk_label', 'view_audit'],
      admin:       ['submit', 'view_p50', 'view_full_cost', 'view_shap', 'view_analogues', 'view_cashflow', 'override', 'view_risk_label', 'view_risk_full', 'view_audit', 'admin_panel'],
    }
    return perms[role]?.includes(permission) ?? false
  }

  return (
    <RoleContext.Provider value={{ role, selectRole, clearRole, can }}>
      {children}
    </RoleContext.Provider>
  )
}

export const useRole = () => useContext(RoleContext)
