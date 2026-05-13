import { useState, useEffect, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  AlertCircle, ChevronDown, ChevronUp, RefreshCw,
  Search, Shield, Lock, FileText, Clock
} from 'lucide-react'
import { useRole } from '../context/RoleContext'
import api from '../api/client'

// ─── helpers ──────────────────────────────────────────────────────────────────
const fmtDate = (s) => {
  if (!s) return '—'
  try {
    return new Date(s).toLocaleString('en-IN', {
      day: '2-digit', month: 'short', year: 'numeric',
      hour: '2-digit', minute: '2-digit', hour12: false
    })
  } catch { return s }
}

const fmtValue = (key, val) => {
  if (val == null || val === '') return '—'
  if (['m1_cost_inr_p10','m1_cost_inr_p50','m1_cost_inr_p90',
       'm1_cost_materials_inr','m1_cost_labour_inr',
       'm1_cost_logistics_inr','m1_cost_overhead_inr'].includes(key)) {
    const n = parseFloat(val)
    return isNaN(n) ? val : `₹${(n / 1e7).toFixed(2)} Cr`
  }
  if (['m3_margin_p10','m3_margin_p50','m3_margin_p90','m3_margin_india_p50'].includes(key)) {
    const n = parseFloat(val)
    return isNaN(n) ? val : `${n.toFixed(1)}%`
  }
  if (key === 'm4_loss_probability') {
    const n = parseFloat(val)
    return isNaN(n) ? val : `${(n * 100).toFixed(1)}%`
  }
  return String(val)
}

const FIELD_LABELS = {
  m1_cost_inr_p10:       'Cost P10',
  m1_cost_inr_p50:       'Cost P50',
  m1_cost_inr_p90:       'Cost P90',
  m1_cost_materials_inr: 'Materials Cost',
  m1_cost_labour_inr:    'Labour Cost',
  m1_cost_logistics_inr: 'Logistics Cost',
  m1_cost_overhead_inr:  'Overhead Cost',
  m3_margin_p10:         'Margin P10',
  m3_margin_p50:         'Margin P50',
  m3_margin_p90:         'Margin P90',
  m3_margin_india_p50:   'India Margin P50',
  m4_loss_probability:   'Loss Probability',
  m4_risk_label:         'Risk Label',
}

const ROLE_COLORS = {
  engineering: 'badge-blue',
  admin:       'badge-red',
  management:  'badge-amber',
  sales:       'badge-muted',
}

// ─── mock data ────────────────────────────────────────────────────────────────
const MOCK_OVERRIDES = [
  { override_id: 'OVR-2026-0008', enquiry_id: 'ENQ-2026-0009', field_name: 'm4_risk_label',          original_value: 'Low',         override_value: 'High',       reason_text: 'Site survey revealed ground instability — scope risk significantly higher than model estimated based on analogues.',          analyst_role: 'engineering', created_at: '2026-05-10T14:32:00' },
  { override_id: 'OVR-2026-0007', enquiry_id: 'ENQ-2026-0008', field_name: 'm1_cost_inr_p50',        original_value: '24500000',    override_value: '31200000',   reason_text: 'Vendor quote received 9 May 2026 — stainless 316L prices up 22% due to nickel tariff. Model trained on 2025 rates.',          analyst_role: 'engineering', created_at: '2026-05-09T11:15:00' },
  { override_id: 'OVR-2026-0006', enquiry_id: 'ENQ-2026-0007', field_name: 'm3_margin_p50',          original_value: '14.2',        override_value: '11.5',       reason_text: 'Client has negotiated a 3% volume discount on top of quoted price — margin shrinks accordingly per commercial team.',             analyst_role: 'admin',       created_at: '2026-05-08T09:44:00' },
  { override_id: 'OVR-2026-0005', enquiry_id: 'ENQ-2026-0006', field_name: 'm4_loss_probability',    original_value: '0.18',        override_value: '0.41',       reason_text: 'Similar HPCL project in 2024 (ENQ-2024-0088) overran by 28%. Same EPC contractor, same region, tight deadline. Flagging.',    analyst_role: 'engineering', created_at: '2026-05-07T16:01:00' },
  { override_id: 'OVR-2026-0004', enquiry_id: 'ENQ-2026-0005', field_name: 'm1_cost_materials_inr',  original_value: '12000000',    override_value: '9800000',    reason_text: 'Negotiated bulk rate with existing supplier — confirmed via procurement on 6 May. Reduces materials estimate by 18%.',           analyst_role: 'engineering', created_at: '2026-05-06T13:22:00' },
  { override_id: 'OVR-2026-0003', enquiry_id: 'ENQ-2026-0004', field_name: 'm3_margin_india_p50',    original_value: '16.8',        override_value: '13.2',       reason_text: 'India component includes GST reversal risk on import duties — adjusted based on legal team advice dated 5 May 2026.',            analyst_role: 'admin',       created_at: '2026-05-05T10:55:00' },
  { override_id: 'OVR-2026-0002', enquiry_id: 'ENQ-2026-0003', field_name: 'm1_cost_inr_p90',        original_value: '38000000',    override_value: '44500000',   reason_text: 'Worst-case revised upward — logistics quote for Middle East route has escalated 30% per freight forwarder email 4 May.',           analyst_role: 'engineering', created_at: '2026-05-04T08:30:00' },
  { override_id: 'OVR-2026-0001', enquiry_id: 'ENQ-2026-0001', field_name: 'm4_risk_label',          original_value: 'Medium',      override_value: 'Low',        reason_text: 'Spoke with client BD — project is essentially awarded, scope fully defined, no ambiguity. Downgrading risk to reflect reality.',  analyst_role: 'engineering', created_at: '2026-05-01T17:10:00' },
]

// ─── sub-components ───────────────────────────────────────────────────────────
function DeltaCell({ fieldName, original, override: ov }) {
  const origNum = parseFloat(original)
  const ovNum   = parseFloat(ov)
  if (isNaN(origNum) || isNaN(ovNum) || original === ov) return null
  const delta = ovNum - origNum
  const pctDelta = origNum !== 0 ? ((delta / Math.abs(origNum)) * 100).toFixed(1) : null
  const up = delta > 0
  return (
    <span className={`font-mono text-xs ml-1.5 ${up ? 'text-red-400' : 'text-green'}`}>
      {up ? '▲' : '▼'} {pctDelta != null ? `${Math.abs(pctDelta)}%` : Math.abs(delta).toFixed(2)}
    </span>
  )
}

function ExpandedReason({ reason }) {
  return (
    <motion.tr
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.15 }}
    >
      <td colSpan={8} className="px-5 sm:px-6 pb-4 pt-0">
        <div className="bg-light-surface2 dark:bg-dark-surface2 rounded-xl p-4 flex items-start gap-3">
          <FileText size={13} className="text-gray-400 shrink-0 mt-0.5" />
          <p className="font-mono text-xs text-gray-300 leading-relaxed">{reason}</p>
        </div>
      </td>
    </motion.tr>
  )
}

function SummaryBar({ overrides }) {
  const byRole = overrides.reduce((acc, o) => {
    acc[o.analyst_role] = (acc[o.analyst_role] || 0) + 1
    return acc
  }, {})
  const byField = overrides.reduce((acc, o) => {
    const label = FIELD_LABELS[o.field_name] || o.field_name
    acc[label] = (acc[label] || 0) + 1
    return acc
  }, {})
  const topField = Object.entries(byField).sort((a,b) => b[1]-a[1])[0]

  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
      <div className="stat-card">
        <div className="stat-label">Total Overrides</div>
        <div className="font-mono text-2xl font-semibold text-green">{overrides.length}</div>
      </div>
      <div className="stat-card">
        <div className="stat-label">By Role</div>
        <div className="flex flex-wrap gap-1 mt-1">
          {Object.entries(byRole).map(([r, n]) => (
            <span key={r} className={`${ROLE_COLORS[r] || 'badge-muted'} badge`}>{r} ×{n}</span>
          ))}
        </div>
      </div>
      <div className="stat-card">
        <div className="stat-label">Most Overridden</div>
        <div className="font-mono text-xs text-dark-bg dark:text-gray-200 mt-1">
          {topField ? <><span className="text-green">{topField[0]}</span> <span className="text-gray-500">×{topField[1]}</span></> : '—'}
        </div>
      </div>
      <div className="stat-card">
        <div className="stat-label">Last Override</div>
        <div className="font-mono text-xs text-dark-bg dark:text-gray-200 mt-1">
          {overrides[0] ? fmtDate(overrides[0].created_at) : '—'}
        </div>
      </div>
    </div>
  )
}

// ─── main page ────────────────────────────────────────────────────────────────
export default function AuditLog() {
  const { role, can } = useRole()

  const [overrides, setOverrides] = useState([])
  const [filtered,  setFiltered]  = useState([])
  const [loading,   setLoading]   = useState(false)
  const [usingMock, setUsingMock] = useState(false)
  const [expandedId, setExpandedId] = useState(null)

  const [search,    setSearch]    = useState('')
  const [roleFilter, setRoleFilter] = useState('')
  const [fieldFilter, setFieldFilter] = useState('')

  // Guard
  if (!can('view_audit')) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh]">
        <div className="card p-8 text-center max-w-sm">
          <Lock size={32} className="text-gray-500 mx-auto mb-3" />
          <p className="font-display font-bold text-dark-bg dark:text-gray-100 mb-1">Access Restricted</p>
          <p className="font-mono text-xs text-gray-500">
            The Audit Log is visible to <span className="text-green">Management</span> and <span className="text-green">Admin</span> roles only.
          </p>
        </div>
      </div>
    )
  }

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const res = await api.get('/overrides')
      const items = Array.isArray(res.data) ? res.data : res.data?.items ?? []
      // Sort newest first
      items.sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
      setOverrides(items)
      setUsingMock(false)
    } catch {
      const mock = [...MOCK_OVERRIDES].sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
      setOverrides(mock)
      setUsingMock(true)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  // Client-side filter
  useEffect(() => {
    let out = [...overrides]
    if (search.trim()) {
      const q = search.toLowerCase()
      out = out.filter(o =>
        o.enquiry_id?.toLowerCase().includes(q) ||
        o.override_id?.toLowerCase().includes(q) ||
        o.reason_text?.toLowerCase().includes(q) ||
        (FIELD_LABELS[o.field_name] || o.field_name)?.toLowerCase().includes(q)
      )
    }
    if (roleFilter)  out = out.filter(o => o.analyst_role === roleFilter)
    if (fieldFilter) out = out.filter(o => o.field_name === fieldFilter)
    setFiltered(out)
  }, [overrides, search, roleFilter, fieldFilter])

  const uniqueRoles  = [...new Set(overrides.map(o => o.analyst_role).filter(Boolean))]
  const uniqueFields = [...new Set(overrides.map(o => o.field_name).filter(Boolean))]

  const inputCls = `
    bg-light-surface2 dark:bg-dark-surface2
    border border-light-border dark:border-dark-border rounded-xl
    px-3 py-2 text-xs font-mono
    text-dark-bg dark:text-gray-100
    placeholder-gray-400 dark:placeholder-gray-600
    outline-none transition-all duration-150
    focus:border-green focus:ring-2 focus:ring-green/20
  `

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
      className="space-y-4"
    >
      {/* ── Header ── */}
      <div className="page-header mb-4">
        <div className="page-eyebrow">○ Governance · Permanent Record</div>
        <h1 className="page-title">Audit Log</h1>
        <p className="page-sub">Every analyst override ever made — immutable, with full justification trail.</p>
      </div>

      {/* ── Mock banner ── */}
      {usingMock && (
        <div className="alert-warn flex items-center gap-2">
          <AlertCircle size={12} className="shrink-0" />
          Backend unavailable — showing sample override records.
        </div>
      )}

      {/* ── Immutability notice ── */}
      <div className="alert-info flex items-start gap-2">
        <Shield size={12} className="shrink-0 mt-0.5" />
        Records in this log cannot be edited or deleted. Every override is permanently stored with the analyst role and timestamp.
      </div>

      {/* ── Summary stats ── */}
      {overrides.length > 0 && !loading && (
        <SummaryBar overrides={overrides} />
      )}

      {/* ── Filter bar ── */}
      <div className="card p-4 flex flex-wrap gap-3 items-end">
        {/* Search */}
        <div className="flex-1 min-w-[180px]">
          <div className="mono-label mb-1.5">Search</div>
          <div className="relative">
            <Search size={12} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
            <input
              type="text"
              placeholder="Enquiry ID, field, reason…"
              value={search}
              onChange={e => setSearch(e.target.value)}
              className={inputCls + ' pl-8 w-full'}
            />
          </div>
        </div>

        {/* Role filter */}
        <div className="min-w-[130px]">
          <div className="mono-label mb-1.5">Analyst Role</div>
          <div className="relative">
            <select value={roleFilter} onChange={e => setRoleFilter(e.target.value)} className={inputCls + ' appearance-none cursor-pointer pr-7 w-full'}>
              <option value="">All roles</option>
              {uniqueRoles.map(r => <option key={r}>{r}</option>)}
            </select>
            <ChevronDown size={12} className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
          </div>
        </div>

        {/* Field filter */}
        <div className="min-w-[160px]">
          <div className="mono-label mb-1.5">Field</div>
          <div className="relative">
            <select value={fieldFilter} onChange={e => setFieldFilter(e.target.value)} className={inputCls + ' appearance-none cursor-pointer pr-7 w-full'}>
              <option value="">All fields</option>
              {uniqueFields.map(f => <option key={f} value={f}>{FIELD_LABELS[f] || f}</option>)}
            </select>
            <ChevronDown size={12} className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
          </div>
        </div>

        {/* Reset + refresh */}
        <div className="flex gap-2 self-end">
          {(search || roleFilter || fieldFilter) && (
            <button onClick={() => { setSearch(''); setRoleFilter(''); setFieldFilter('') }}
              className="btn-ghost px-3 py-2 text-xs">
              Clear
            </button>
          )}
          <button onClick={load} disabled={loading} className="btn-ghost flex items-center gap-1.5 px-3 py-2 text-xs">
            <RefreshCw size={11} className={loading ? 'animate-spin' : ''} /> Refresh
          </button>
        </div>
      </div>

      {/* ── Table ── */}
      <div className="card overflow-hidden">
        <div className="flex items-center justify-between px-5 sm:px-6 py-4 border-b border-light-border dark:border-dark-border">
          <div className="flex items-center gap-2">
            <div className="status-dot" />
            <span className="font-mono text-xs text-gray-400">
              {loading ? 'Loading…' : `${filtered.length} record${filtered.length !== 1 ? 's' : ''}${filtered.length !== overrides.length ? ` (${overrides.length} total)` : ''}`}
            </span>
          </div>
        </div>

        <div className="overflow-x-auto">
          <AnimatePresence mode="wait">
            {loading ? (
              <motion.div key="loading" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
                className="flex items-center justify-center py-16">
                <div className="flex items-center gap-3 font-mono text-xs text-gray-400">
                  <div className="status-dot" /> Loading audit records…
                </div>
              </motion.div>
            ) : filtered.length === 0 ? (
              <motion.div key="empty" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
                className="flex flex-col items-center justify-center py-16 gap-3">
                <Clock size={28} className="text-gray-500" />
                <p className="font-mono text-xs text-gray-500">No override records match your filters.</p>
              </motion.div>
            ) : (
              <motion.table key="table" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
                className="data-table min-w-full">
                <thead>
                  <tr>
                    <th className="pl-5 sm:pl-6 w-8"></th>
                    <th>Override ID</th>
                    <th>Enquiry</th>
                    <th>Field</th>
                    <th className="hidden sm:table-cell">Original</th>
                    <th>New Value</th>
                    <th className="hidden md:table-cell">Analyst</th>
                    <th className="pr-5 sm:pr-6 hidden lg:table-cell">Timestamp</th>
                  </tr>
                </thead>
                <tbody>
                  {filtered.map((row, i) => {
                    const id = row.override_id || String(i)
                    const isOpen = expandedId === id
                    return (
                      <AnimatePresence key={id} mode="sync">
                        <motion.tr
                          initial={{ opacity: 0, y: 4 }}
                          animate={{ opacity: 1, y: 0 }}
                          transition={{ delay: i * 0.025, duration: 0.2 }}
                          onClick={() => setExpandedId(prev => prev === id ? null : id)}
                          className="cursor-pointer"
                        >
                          {/* Expand */}
                          <td className="pl-5 sm:pl-6">
                            <button className="text-gray-400 hover:text-green transition-colors">
                              {isOpen ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                            </button>
                          </td>

                          {/* Override ID */}
                          <td>
                            <span className="font-mono text-xs text-gray-400">{row.override_id || '—'}</span>
                          </td>

                          {/* Enquiry ID */}
                          <td>
                            <span className="font-mono text-xs text-green">{row.enquiry_id || '—'}</span>
                          </td>

                          {/* Field name */}
                          <td>
                            <span className="font-mono text-xs">
                              {FIELD_LABELS[row.field_name] || row.field_name || '—'}
                            </span>
                          </td>

                          {/* Original */}
                          <td className="hidden sm:table-cell">
                            <span className="font-mono text-xs text-gray-500 line-through">
                              {fmtValue(row.field_name, row.original_value)}
                            </span>
                          </td>

                          {/* New value + delta */}
                          <td>
                            <span className="font-mono text-xs text-dark-bg dark:text-gray-100">
                              {fmtValue(row.field_name, row.override_value)}
                            </span>
                            <DeltaCell
                              fieldName={row.field_name}
                              original={row.original_value}
                              override={row.override_value}
                            />
                          </td>

                          {/* Analyst role */}
                          <td className="hidden md:table-cell">
                            <span className={`${ROLE_COLORS[row.analyst_role] || 'badge-muted'} badge`}>
                              {row.analyst_role || '—'}
                            </span>
                          </td>

                          {/* Timestamp */}
                          <td className="pr-5 sm:pr-6 hidden lg:table-cell">
                            <span className="font-mono text-xs text-gray-400">
                              {fmtDate(row.created_at)}
                            </span>
                          </td>
                        </motion.tr>

                        {/* Reason text expansion */}
                        {isOpen && (
                          <ExpandedReason key={`${id}-reason`} reason={row.reason_text} />
                        )}
                      </AnimatePresence>
                    )
                  })}
                </tbody>
              </motion.table>
            )}
          </AnimatePresence>
        </div>
      </div>

    </motion.div>
  )
}