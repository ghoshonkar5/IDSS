import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Search, Filter, ChevronLeft, ChevronRight, ChevronDown,
  Clock, AlertCircle, RefreshCw, ExternalLink, FileText, Copy
} from 'lucide-react'
import { getHistory } from '../api/client'
import { useRole } from '../context/RoleContext'

// ─── constants ───────────────────────────────────────────────────────────────
const STAGES   = ['', 'Prospect', 'Qualified', 'Proposal', 'Negotiation', 'Closed']
const REGIONS  = ['', 'North_India', 'South_India', 'East_India', 'West_India', 'Middle_East', 'Southeast_Asia', 'Europe', 'Africa']
const PAGE_SIZE = 15

// ─── helpers ─────────────────────────────────────────────────────────────────
const fmtCr = (n) =>
  n == null ? '—' : `₹${(n / 1e7).toFixed(2)} Cr`

const fmtDate = (s) => {
  if (!s) return '—'
  try {
    return new Date(s).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })
  } catch { return s }
}

const stageBadge = (stage) => {
  const map = {
    Prospect:    'badge-muted',
    Qualified:   'badge-blue',
    Proposal:    'badge-amber',
    Negotiation: 'badge-amber',
    Closed:      'badge-green',
  }
  return map[stage] || 'badge-muted'
}

// ─── sub-components ──────────────────────────────────────────────────────────
function FilterBar({ filters, setFilters, onReset }) {
  const inputCls = `
    bg-light-surface2 dark:bg-dark-surface2
    border border-light-border dark:border-dark-border rounded-xl
    px-3 py-2 text-xs font-mono
    text-dark-bg dark:text-gray-100
    placeholder-gray-400 dark:placeholder-gray-600
    outline-none transition-all duration-150
    focus:border-green focus:ring-2 focus:ring-green/20
  `
  const selectCls = inputCls + ' appearance-none cursor-pointer pr-7'

  return (
    <div className="card p-4 flex flex-wrap gap-3 items-end">
      {/* Search */}
      <div className="flex-1 min-w-[180px]">
        <div className="mono-label mb-1.5">Search</div>
        <div className="relative">
          <Search size={12} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
          <input
            type="text"
            placeholder="Client, ID, category…"
            value={filters.q}
            onChange={e => setFilters(f => ({ ...f, q: e.target.value, page: 1 }))}
            className={inputCls + ' pl-8 w-full'}
          />
        </div>
      </div>

      {/* Sales stage */}
      <div className="min-w-[140px]">
        <div className="mono-label mb-1.5">Stage</div>
        <div className="relative">
          <select
            value={filters.sales_stage}
            onChange={e => setFilters(f => ({ ...f, sales_stage: e.target.value, page: 1 }))}
            className={selectCls}
          >
            <option value="">All stages</option>
            {STAGES.filter(Boolean).map(s => <option key={s}>{s}</option>)}
          </select>
          <ChevronDown size={12} className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
        </div>
      </div>

      {/* Region */}
      <div className="min-w-[150px]">
        <div className="mono-label mb-1.5">Region</div>
        <div className="relative">
          <select
            value={filters.region}
            onChange={e => setFilters(f => ({ ...f, region: e.target.value, page: 1 }))}
            className={selectCls}
          >
            <option value="">All regions</option>
            {REGIONS.filter(Boolean).map(r => <option key={r}>{r}</option>)}
          </select>
          <ChevronDown size={12} className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
        </div>
      </div>

      {/* Date from */}
      <div className="min-w-[140px]">
        <div className="mono-label mb-1.5">From</div>
        <input
          type="date"
          value={filters.date_from}
          onChange={e => setFilters(f => ({ ...f, date_from: e.target.value, page: 1 }))}
          className={inputCls}
        />
      </div>

      {/* Date to */}
      <div className="min-w-[140px]">
        <div className="mono-label mb-1.5">To</div>
        <input
          type="date"
          value={filters.date_to}
          onChange={e => setFilters(f => ({ ...f, date_to: e.target.value, page: 1 }))}
          className={inputCls}
        />
      </div>

      {/* Reset */}
      <button
        onClick={onReset}
        className="btn-ghost flex items-center gap-1.5 px-3 py-2 text-xs self-end"
      >
        <RefreshCw size={11} /> Reset
      </button>
    </div>
  )
}

function Pagination({ page, totalPages, total, onPage }) {
  if (totalPages <= 1) return null
  const pages = []
  const delta = 2
  for (let i = Math.max(1, page - delta); i <= Math.min(totalPages, page + delta); i++) pages.push(i)

  return (
    <div className="flex items-center justify-between flex-wrap gap-3 pt-2">
      <span className="font-mono text-xs text-gray-500">
        {total} record{total !== 1 ? 's' : ''}
      </span>
      <div className="flex items-center gap-1">
        <button
          onClick={() => onPage(page - 1)}
          disabled={page === 1}
          className="btn-ghost px-2 py-1.5 disabled:opacity-30"
        >
          <ChevronLeft size={13} />
        </button>

        {pages[0] > 1 && (
          <>
            <button onClick={() => onPage(1)} className={`btn-ghost px-2.5 py-1.5 text-xs ${1 === page ? 'border-green text-green' : ''}`}>1</button>
            {pages[0] > 2 && <span className="font-mono text-xs text-gray-500 px-1">…</span>}
          </>
        )}

        {pages.map(p => (
          <button
            key={p}
            onClick={() => onPage(p)}
            className={`btn-ghost px-2.5 py-1.5 text-xs ${p === page ? 'border-green text-green bg-green-dim' : ''}`}
          >
            {p}
          </button>
        ))}

        {pages[pages.length - 1] < totalPages && (
          <>
            {pages[pages.length - 1] < totalPages - 1 && <span className="font-mono text-xs text-gray-500 px-1">…</span>}
            <button onClick={() => onPage(totalPages)} className={`btn-ghost px-2.5 py-1.5 text-xs ${totalPages === page ? 'border-green text-green' : ''}`}>{totalPages}</button>
          </>
        )}

        <button
          onClick={() => onPage(page + 1)}
          disabled={page === totalPages}
          className="btn-ghost px-2 py-1.5 disabled:opacity-30"
        >
          <ChevronRight size={13} />
        </button>
      </div>
    </div>
  )
}

// ─── mock data fallback (when backend unavailable) ───────────────────────────
function mockHistory(filters, page) {
  const categories = ['Cat_A_Valves', 'Cat_B_Flanges', 'Cat_C_Pipework', 'Cat_D_Control_Systems', 'Cat_E_Electrical']
  const stages = ['Prospect', 'Qualified', 'Proposal', 'Negotiation', 'Closed']
  const regions = ['North_India', 'South_India', 'Middle_East', 'West_India', 'Europe']
  const clients = ['Reliance Industries Ltd', 'ONGC Ltd', 'IOCL', 'HPCL', 'BPCL', 'Adani Gas', 'NTPC Ltd', 'BHEL', 'L&T ECC', 'Tata Power']

  const all = Array.from({ length: 10 }, (_, i) => ({
    enquiry_id: `ENQ-2026-${String(i + 1).padStart(4, '0')}`,
    client_name: clients[i % clients.length],
    product_category: categories[i % categories.length],
    region: regions[i % regions.length],
    sales_stage: stages[i % stages.length],
    quoted_value: (1 + i * 0.7) * 1e7,
    enquiry_date: `2026-0${(i % 3) + 1}-${String((i * 3 + 5) % 28 + 1).padStart(2, '0')}`,
    win_probability_pct: 30 + (i * 7) % 60,
    m4_risk_label: ['Low', 'Medium', 'High'][i % 3],
  }))

  // simple client-side filter for mock
  let filtered = all.filter(r => {
    if (filters.q) {
      const q = filters.q.toLowerCase()
      if (!r.client_name.toLowerCase().includes(q) && !r.enquiry_id.toLowerCase().includes(q)) return false
    }
    if (filters.sales_stage && r.sales_stage !== filters.sales_stage) return false
    if (filters.region && r.region !== filters.region) return false
    return true
  })

  const total = filtered.length
  const items = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)
  return { items, total, total_pages: Math.max(1, Math.ceil(total / PAGE_SIZE)) }
}

// ─── main page ────────────────────────────────────────────────────────────────
const INIT_FILTERS = { q: '', sales_stage: '', region: '', date_from: '', date_to: '', page: 1 }

export default function History() {
  const navigate = useNavigate()
  const { role, can } = useRole()

  const [filters, setFilters] = useState(INIT_FILTERS)
  const [data, setData]       = useState(null)   // { items, total, total_pages }
  const [loading, setLoading] = useState(false)
  const [error, setError]     = useState('')
  const [usingMock, setUsingMock] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const params = {
        page:       filters.page,
        page_size:  PAGE_SIZE,
        ...(filters.sales_stage && { sales_stage: filters.sales_stage }),
        ...(filters.date_from   && { date_from:   filters.date_from }),
        ...(filters.date_to     && { date_to:      filters.date_to }),
      }
      const res = await getHistory(params)
      const raw = res.data
      // API may return { items, total, total_pages } or a plain array
      if (Array.isArray(raw)) {
        const items = raw.filter(r => {
          if (filters.q) {
            const q = filters.q.toLowerCase()
            return r.client_name?.toLowerCase().includes(q) ||
                   r.enquiry_id?.toLowerCase().includes(q) ||
                   r.product_category?.toLowerCase().includes(q)
          }
          if (filters.region && r.region !== filters.region) return false
          return true
        })
        setData({ items, total: items.length, total_pages: 1 })
      } else {
        setData(raw)
      }
      setUsingMock(false)
    } catch {
      // Backend not running — show mock data so the UI is still useful
      const mock = mockHistory(filters, filters.page)
      setData(mock)
      setUsingMock(true)
    } finally {
      setLoading(false)
    }
  }, [filters])

  useEffect(() => { load() }, [load])

  const handleRowClick = (enq) => {
    // Re-use sessionStorage slot — if there's already a result for this ID use it;
    // otherwise navigate with the enquiry_id so Results can try to fetch it.
    const existing = sessionStorage.getItem('idss-last-result')
    if (existing) {
      try {
        const parsed = JSON.parse(existing)
        if (parsed.enquiry_id === enq.enquiry_id) {
          navigate('/results')
          return
        }
      } catch { /* ignore */ }
    }
    // Store a lightweight stub so Results shows something useful
    sessionStorage.setItem('idss-last-result', JSON.stringify(enq))
    navigate('/results')
  }

  const riskColor = (label) => {
    if (!label) return 'badge-muted'
    if (label.toLowerCase() === 'low')    return 'badge-green'
    if (label.toLowerCase() === 'medium') return 'badge-amber'
    if (label.toLowerCase() === 'high')   return 'badge-red'
    return 'badge-muted'
  }

  const items      = data?.items       ?? []
  const total      = data?.total       ?? 0
  const totalPages = data?.total_pages ?? 1

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
      className="space-y-4"
    >
      {/* ── Header ── */}
      <div className="page-header mb-4">
        <div className="page-eyebrow">○ Enquiry History</div>
        <h1 className="page-title">All Submissions</h1>
        <p className="page-sub">Browse, filter, and re-open any past enquiry.</p>
      </div>

      {/* ── Mock data banner ── */}
      {usingMock && (
        <div className="alert-warn flex items-center gap-2">
          <AlertCircle size={12} className="shrink-0" />
          Backend unavailable — showing sample data. Start the API on port 8000 to see real records.
        </div>
      )}

      {/* ── Filters ── */}
      <FilterBar
        filters={filters}
        setFilters={setFilters}
        onReset={() => setFilters(INIT_FILTERS)}
      />

      {/* ── Table card ── */}
      <div className="card overflow-hidden">

        {/* Table header row */}
        <div className="flex items-center justify-between px-5 sm:px-6 py-4 border-b border-light-border dark:border-dark-border">
          <div className="flex items-center gap-2">
            <div className="status-dot" />
            <span className="font-mono text-xs text-gray-400">
              {loading ? 'Loading…' : `${total} record${total !== 1 ? 's' : ''}`}
            </span>
          </div>
          <button
            onClick={load}
            disabled={loading}
            className="btn-ghost flex items-center gap-1.5 px-3 py-1.5 text-xs"
          >
            <RefreshCw size={11} className={loading ? 'animate-spin' : ''} /> Refresh
          </button>
        </div>

        {/* Table */}
        <div className="overflow-x-auto">
          <AnimatePresence mode="wait">
            {loading ? (
              <motion.div
                key="loading"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="flex items-center justify-center py-16"
              >
                <div className="flex items-center gap-3 font-mono text-xs text-gray-400">
                  <div className="status-dot" />
                  Fetching history…
                </div>
              </motion.div>
            ) : items.length === 0 ? (
              <motion.div
                key="empty"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="flex flex-col items-center justify-center py-16 gap-3"
              >
                <FileText size={28} className="text-gray-500" />
                <p className="font-mono text-xs text-gray-500">No enquiries match your filters.</p>
                <button
                  onClick={() => setFilters(INIT_FILTERS)}
                  className="btn-ghost px-4 py-1.5 text-xs"
                >
                  Clear filters
                </button>
              </motion.div>
            ) : (
              <motion.table
                key="table"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="data-table min-w-full"
              >
                <thead>
                  <tr>
                    <th className="pl-5 sm:pl-6">ID</th>
                    <th>Client</th>
                    <th className="hidden md:table-cell">Category</th>
                    <th className="hidden lg:table-cell">Region</th>
                    <th>Stage</th>
                    <th className="hidden sm:table-cell">Quoted Value</th>
                    <th className="hidden sm:table-cell">Date</th>
                    {(role === 'engineering' || role === 'admin') && (
                      <th className="hidden lg:table-cell">Win %</th>
                    )}
                    <th className="hidden md:table-cell">Risk</th>
                    <th className="pr-5 sm:pr-6 text-right">Open</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((row, i) => (
                    <motion.tr
                      key={row.enquiry_id || i}
                      initial={{ opacity: 0, y: 6 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: i * 0.03, duration: 0.25 }}
                      onClick={() => handleRowClick(row)}
                      className="cursor-pointer"
                    >
                      <td className="pl-5 sm:pl-6">
                        <span className="text-green font-mono text-xs">{row.enquiry_id || '—'}</span>
                      </td>
                      <td>
                        <span className="font-mono text-xs truncate max-w-[140px] block">
                          {row.client_name || '—'}
                        </span>
                      </td>
                      <td className="hidden md:table-cell">
                        <span className="font-mono text-xs text-gray-400 truncate max-w-[120px] block">
                          {row.product_category?.replace('Cat_', '').replace('_', ' ') || '—'}
                        </span>
                      </td>
                      <td className="hidden lg:table-cell">
                        <span className="font-mono text-xs text-gray-400">
                          {row.region?.replace(/_/g, ' ') || '—'}
                        </span>
                      </td>
                      <td>
                        <span className={stageBadge(row.sales_stage)}>
                          {row.sales_stage || '—'}
                        </span>
                      </td>
                      <td className="hidden sm:table-cell">
                        <span className="font-mono text-xs">
                          {fmtCr(row.quoted_value ?? row.total_sales_value_overall_inr)}
                        </span>
                      </td>
                      <td className="hidden sm:table-cell">
                        <span className="font-mono text-xs text-gray-400">
                          {fmtDate(row.enquiry_date)}
                        </span>
                      </td>
                      {(role === 'engineering' || role === 'admin') && (
                        <td className="hidden lg:table-cell">
                          <span className="font-mono text-xs">
                            {row.win_probability_pct != null ? `${Math.round(row.win_probability_pct)}%` : '—'}
                          </span>
                        </td>
                      )}
                      <td className="hidden md:table-cell">
                        {row.m4_risk_label
                          ? <span className={riskColor(row.m4_risk_label)}>{row.m4_risk_label}</span>
                          : <span className="font-mono text-xs text-gray-600">—</span>
                        }
                      </td>
                      <td className="pr-5 sm:pr-6 text-right">
                        <div className="flex items-center justify-end gap-1">
                          <button
                            onClick={(e) => {
                              e.stopPropagation()
                              const reuse = {
                                enquiry_id: row.enquiry_id,
                                client_name: row.client_name || '',
                                product_category: row.product_category || 'Cat_A_Valves',
                                region: row.region || 'North_India',
                                sales_stage: row.sales_stage || 'Proposal',
                                channel: row.channel || 'Direct',
                                probability_tier: row.probability_tier || 'Medium',
                                win_probability_pct: row.win_probability_pct || 50,
                                quoted_value: row.quoted_value || 1000000,
                                currency_overall: row.currency_overall || 'INR',
                                total_sales_value_overall: row.total_sales_value_overall || 1000000,
                                fx_rate_overall: row.fx_rate_overall || 1,
                                currency_india: row.currency_india || 'INR',
                                total_sales_value_india: row.total_sales_value_india || 1000000,
                                fx_rate_india: row.fx_rate_india || 1,
                                india_share_pct: row.india_share_pct || 100,
                              }
                              sessionStorage.setItem('idss-reuse-enquiry', JSON.stringify(reuse))
                              navigate('/enquiry')
                            }}
                            className="btn-ghost p-1.5 inline-flex items-center justify-center text-gray-500 hover:text-blue-400 transition-colors"
                            title="Reuse as new enquiry"
                          >
                            <Copy size={11} />
                          </button>
                          <button
                            onClick={(e) => { e.stopPropagation(); handleRowClick(row) }}
                            className="btn-ghost p-1.5 inline-flex items-center justify-center"
                            title="Open result"
                          >
                            <ExternalLink size={11} />
                          </button>
                        </div>
                      </td>
                    </motion.tr>
                  ))}
                </tbody>
              </motion.table>
            )}
          </AnimatePresence>
        </div>

        {/* Pagination */}
        {!loading && items.length > 0 && (
          <div className="px-5 sm:px-6 py-4 border-t border-light-border dark:border-dark-border">
            <Pagination
              page={filters.page}
              totalPages={totalPages}
              total={total}
              onPage={(p) => setFilters(f => ({ ...f, page: p }))}
            />
          </div>
        )}
      </div>

      {/* ── Quick stats strip (management / admin) ── */}
      {(role === 'management' || role === 'admin') && items.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            {
              label: 'Total Shown',
              value: total,
              unit: 'records',
            },
            {
              label: 'Closed',
              value: items.filter(r => r.sales_stage === 'Closed').length,
              unit: 'of ' + items.length,
            },
            {
              label: 'High Risk',
              value: items.filter(r => r.m4_risk_label?.toLowerCase() === 'high').length,
              unit: 'flagged',
            },
            {
              label: 'Avg Win Prob',
              value: items.filter(r => r.win_probability_pct != null).length > 0
                ? Math.round(
                    items.reduce((s, r) => s + (r.win_probability_pct ?? 0), 0) /
                    items.filter(r => r.win_probability_pct != null).length
                  ) + '%'
                : '—',
              unit: 'across shown',
            },
          ].map(({ label, value, unit }) => (
            <div key={label} className="stat-card">
              <div className="stat-label">{label}</div>
              <div className="font-mono text-xl font-semibold text-green leading-tight">{value}</div>
              <div className="font-mono text-xs text-gray-500 mt-0.5">{unit}</div>
            </div>
          ))}
        </div>
      )}

    </motion.div>
  )
}