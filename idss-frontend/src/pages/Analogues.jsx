import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  AlertCircle, ChevronDown, ChevronUp, Layers,
  TrendingUp, TrendingDown, Minus, RefreshCw, Search, Info
} from 'lucide-react'
import { getSimilar } from '../api/client'
import { useRole } from '../context/RoleContext'

// ─── helpers ─────────────────────────────────────────────────────────────────
const fmtCr   = (n)       => n == null ? '—' : `₹${(n / 1e7).toFixed(2)} Cr`
const fmtDate = (s)       => { try { return new Date(s).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) } catch { return s || '—' } }
const pct     = (n, d=1)  => n == null ? '—' : `${Number(n).toFixed(d)}%`
const simPct  = (n)       => n == null ? '—' : `${Math.round(n * 100)}%`

// ─── mock data ────────────────────────────────────────────────────────────────
const MOCK_ANALOGUES = [
  { enquiry_id: 'ENQ-2025-0042', client_name: 'ONGC Ltd', product_category: 'Cat_A_Valves', region: 'North_India', actual_cost_inr: 2.4e7, actual_margin_pct: 14.2, project_outcome: 'profit', project_duration_days: 180, similarity_score: 0.97, win_probability_pct: 65, sales_stage: 'Closed', enquiry_date: '2025-03-12' },
  { enquiry_id: 'ENQ-2025-0031', client_name: 'Reliance Industries', product_category: 'Cat_A_Valves', region: 'West_India', actual_cost_inr: 3.1e7, actual_margin_pct: 17.8, project_outcome: 'profit', project_duration_days: 210, similarity_score: 0.93, win_probability_pct: 72, sales_stage: 'Closed', enquiry_date: '2025-01-08' },
  { enquiry_id: 'ENQ-2024-0088', client_name: 'HPCL', product_category: 'Cat_B_Flanges', region: 'South_India', actual_cost_inr: 1.8e7, actual_margin_pct: -3.1, project_outcome: 'loss', project_duration_days: 240, similarity_score: 0.89, win_probability_pct: 81, sales_stage: 'Closed', enquiry_date: '2024-09-22' },
  { enquiry_id: 'ENQ-2025-0019', client_name: 'NTPC Ltd', product_category: 'Cat_A_Valves', region: 'North_India', actual_cost_inr: 2.9e7, actual_margin_pct: 11.5, project_outcome: 'profit', project_duration_days: 195, similarity_score: 0.86, win_probability_pct: 58, sales_stage: 'Closed', enquiry_date: '2025-02-14' },
  { enquiry_id: 'ENQ-2024-0067', client_name: 'BHEL', product_category: 'Cat_C_Pipework', region: 'East_India', actual_cost_inr: 4.2e7, actual_margin_pct: 0.8, project_outcome: 'breakeven', project_duration_days: 300, similarity_score: 0.82, win_probability_pct: 76, sales_stage: 'Closed', enquiry_date: '2024-07-03' },
  { enquiry_id: 'ENQ-2024-0051', client_name: 'Adani Gas', product_category: 'Cat_A_Valves', region: 'West_India', actual_cost_inr: 3.6e7, actual_margin_pct: 19.4, project_outcome: 'profit', project_duration_days: 165, similarity_score: 0.79, win_probability_pct: 61, sales_stage: 'Closed', enquiry_date: '2024-05-18' },
  { enquiry_id: 'ENQ-2024-0039', client_name: 'L&T ECC', product_category: 'Cat_D_Control_Systems', region: 'South_India', actual_cost_inr: 5.1e7, actual_margin_pct: 13.7, project_outcome: 'profit', project_duration_days: 270, similarity_score: 0.75, win_probability_pct: 49, sales_stage: 'Closed', enquiry_date: '2024-04-01' },
  { enquiry_id: 'ENQ-2023-0112', client_name: 'IOCL', product_category: 'Cat_B_Flanges', region: 'North_India', actual_cost_inr: 2.2e7, actual_margin_pct: -5.6, project_outcome: 'loss', project_duration_days: 320, similarity_score: 0.71, win_probability_pct: 88, sales_stage: 'Closed', enquiry_date: '2023-11-09' },
  { enquiry_id: 'ENQ-2023-0094', client_name: 'Tata Power', product_category: 'Cat_E_Electrical', region: 'West_India', actual_cost_inr: 6.8e7, actual_margin_pct: 16.1, project_outcome: 'profit', project_duration_days: 240, similarity_score: 0.68, win_probability_pct: 55, sales_stage: 'Closed', enquiry_date: '2023-09-27' },
  { enquiry_id: 'ENQ-2023-0071', client_name: 'BPCL', product_category: 'Cat_A_Valves', region: 'South_India', actual_cost_inr: 1.5e7, actual_margin_pct: 9.2, project_outcome: 'profit', project_duration_days: 150, similarity_score: 0.64, win_probability_pct: 67, sales_stage: 'Closed', enquiry_date: '2023-08-15' },
]

// ─── sub-components ───────────────────────────────────────────────────────────
function OutcomeBadge({ outcome }) {
  if (!outcome) return <span className="badge-muted badge">—</span>
  const map = { profit: 'badge-green', loss: 'badge-red', breakeven: 'badge-amber' }
  const icons = { profit: <TrendingUp size={10} />, loss: <TrendingDown size={10} />, breakeven: <Minus size={10} /> }
  return (
    <span className={`${map[outcome] || 'badge-muted'} badge inline-flex items-center gap-1`}>
      {icons[outcome]} {outcome}
    </span>
  )
}

function SimilarityBar({ score }) {
  const pctVal = Math.round((score ?? 0) * 100)
  const color = pctVal >= 85 ? '#8DC63F' : pctVal >= 70 ? '#F59E0B' : '#6B7280'
  return (
    <div className="flex items-center gap-2 min-w-[80px]">
      <div className="flex-1 h-1.5 rounded-full bg-light-surface2 dark:bg-dark-surface2 overflow-hidden">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${pctVal}%` }}
          transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
          className="h-full rounded-full"
          style={{ background: color }}
        />
      </div>
      <span className="font-mono text-xs tabular-nums" style={{ color }}>{pctVal}%</span>
    </div>
  )
}

function ExpandedRow({ row, role }) {
  return (
    <motion.tr
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.2 }}
    >
      <td colSpan={10} className="px-5 sm:px-6 pb-4 pt-0">
        <div className="bg-light-surface2 dark:bg-dark-surface2 rounded-xl p-4 grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div>
            <div className="mono-label mb-1">Enquiry Date</div>
            <div className="font-mono text-xs text-dark-bg dark:text-gray-200">{fmtDate(row.enquiry_date)}</div>
          </div>
          <div>
            <div className="mono-label mb-1">Duration</div>
            <div className="font-mono text-xs text-dark-bg dark:text-gray-200">
              {row.project_duration_days != null ? `${row.project_duration_days} days` : '—'}
            </div>
          </div>
          {(role === 'engineering' || role === 'admin') && (
            <div>
              <div className="mono-label mb-1">Win Prob. at Bid</div>
              <div className="font-mono text-xs text-dark-bg dark:text-gray-200">
                {row.win_probability_pct != null ? `${Math.round(row.win_probability_pct)}%` : '—'}
              </div>
            </div>
          )}
          <div>
            <div className="mono-label mb-1">Sales Stage</div>
            <div className="font-mono text-xs text-dark-bg dark:text-gray-200">{row.sales_stage || '—'}</div>
          </div>
          {(role === 'engineering' || role === 'admin') && row.actual_margin_pct != null && (
            <div className="col-span-2">
              <div className="mono-label mb-1">Actual Margin</div>
              <div className={`font-mono text-lg font-semibold ${row.actual_margin_pct >= 0 ? 'text-green' : 'text-red-400'}`}>
                {pct(row.actual_margin_pct)}
              </div>
            </div>
          )}
        </div>
      </td>
    </motion.tr>
  )
}

function SummaryStats({ analogues, role }) {
  const outcomes = analogues.map(a => a.project_outcome)
  const profits   = outcomes.filter(o => o === 'profit').length
  const losses    = outcomes.filter(o => o === 'loss').length
  const breakeven = outcomes.filter(o => o === 'breakeven').length

  const margins = analogues.map(a => a.actual_margin_pct).filter(n => n != null)
  const avgMargin = margins.length ? (margins.reduce((s, n) => s + n, 0) / margins.length) : null

  const costs = analogues.map(a => a.actual_cost_inr).filter(n => n != null)
  const avgCost = costs.length ? costs.reduce((s, n) => s + n, 0) / costs.length : null

  const avgSim = analogues.length
    ? analogues.reduce((s, a) => s + (a.similarity_score ?? 0), 0) / analogues.length
    : null

  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
      <div className="stat-card">
        <div className="stat-label">Outcome Mix</div>
        <div className="flex items-center gap-1.5 mt-1 flex-wrap">
          <span className="badge-green badge">{profits}P</span>
          <span className="badge-red badge">{losses}L</span>
          {breakeven > 0 && <span className="badge-amber badge">{breakeven}B</span>}
        </div>
        <div className="font-mono text-xs text-gray-500 mt-1">
          {analogues.length > 0 ? `${Math.round((losses / analogues.length) * 100)}% loss rate` : '—'}
        </div>
      </div>
      {(role === 'engineering' || role === 'admin' || role === 'management') && (
        <div className="stat-card">
          <div className="stat-label">Avg Margin</div>
          <div className={`font-mono text-2xl font-semibold ${avgMargin != null && avgMargin >= 0 ? 'text-green' : 'text-red-400'}`}>
            {pct(avgMargin)}
          </div>
        </div>
      )}
      <div className="stat-card">
        <div className="stat-label">Avg Cost</div>
        <div className="font-mono text-2xl font-semibold text-green">{fmtCr(avgCost)}</div>
      </div>
      <div className="stat-card">
        <div className="stat-label">Avg Similarity</div>
        <div className="font-mono text-2xl font-semibold text-green">{simPct(avgSim)}</div>
      </div>
    </div>
  )
}

// ─── main page ────────────────────────────────────────────────────────────────
export default function Analogues() {
  const { role, can } = useRole()

  const [analogues, setAnalogues] = useState([])
  const [loading, setLoading]     = useState(false)
  const [error, setError]         = useState('')
  const [usingMock, setUsingMock] = useState(false)
  const [expandedId, setExpandedId] = useState(null)
  const [enquiryId, setEnquiryId] = useState('')
  const [inputVal, setInputVal]   = useState('')

  // On mount — try to load analogues for the last submitted enquiry
  useEffect(() => {
    const raw = sessionStorage.getItem('idss-last-result')
    if (raw) {
      try {
        const parsed = JSON.parse(raw)
        const id = parsed.enquiry_id
        // Use stored analogues if present
        if (parsed.analogues?.length) {
          setAnalogues(parsed.analogues)
          setEnquiryId(id || '')
          setUsingMock(false)
          return
        }
        if (id) {
          setEnquiryId(id)
          setInputVal(id)
          fetchSimilar(id)
          return
        }
      } catch { /* ignore */ }
    }
    // No session result — show mock
    setAnalogues(MOCK_ANALOGUES)
    setUsingMock(true)
  }, [])

  const fetchSimilar = async (id) => {
    if (!id?.trim()) return
    setLoading(true)
    setError('')
    try {
      const res = await getSimilar({ enquiry_id: id.trim() })
      const items = Array.isArray(res.data) ? res.data : res.data?.analogues ?? res.data?.items ?? []
      if (items.length === 0) throw new Error('empty')
      setAnalogues(items)
      setEnquiryId(id.trim())
      setUsingMock(false)
    } catch (err) {
      if (err.message === 'empty') {
        setError('No analogues returned for this enquiry ID.')
      } else {
        // Backend down — fall back to mock
        setAnalogues(MOCK_ANALOGUES)
        setUsingMock(true)
      }
    } finally {
      setLoading(false)
    }
  }

  const handleSearch = (e) => {
    e.preventDefault()
    fetchSimilar(inputVal)
  }

  const toggleRow = (id) => setExpandedId(prev => prev === id ? null : id)

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
      className="space-y-4"
    >
      {/* ── Header ── */}
      <div className="page-header mb-4">
        <div className="page-eyebrow">○ Retrieval · FAISS</div>
        <h1 className="page-title">Similar Historical Projects</h1>
        <p className="page-sub">Top-K analogues retrieved by AI vector similarity — the same projects that trained the prediction.</p>
      </div>

      {/* ── Lookup bar ── */}
      <div className="card p-4">
        <form onSubmit={handleSearch} className="flex gap-3 items-end flex-wrap">
          <div className="flex-1 min-w-[200px]">
            <div className="mono-label mb-1.5">Enquiry ID</div>
            <div className="relative">
              <Search size={12} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
              <input
                type="text"
                placeholder="ENQ-2026-0001"
                value={inputVal}
                onChange={e => setInputVal(e.target.value)}
                className="
                  w-full bg-light-surface2 dark:bg-dark-surface2
                  border border-light-border dark:border-dark-border rounded-xl
                  pl-8 pr-4 py-2.5 text-xs font-mono
                  text-dark-bg dark:text-gray-100
                  placeholder-gray-400 dark:placeholder-gray-600
                  outline-none transition-all duration-150
                  focus:border-green focus:ring-2 focus:ring-green/20
                "
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={loading || !inputVal.trim()}
            className="btn-primary flex items-center gap-2 px-5 py-2.5 text-sm disabled:opacity-50"
          >
            {loading
              ? <><RefreshCw size={13} className="animate-spin" /> Loading…</>
              : <><Search size={13} /> Find Analogues</>
            }
          </button>
          {enquiryId && !usingMock && (
            <div className="font-mono text-xs text-gray-400 self-end pb-0.5">
              Showing for <span className="text-green">{enquiryId}</span>
            </div>
          )}
        </form>
      </div>

      {/* ── Banners ── */}
      {usingMock && (
        <div className="alert-warn flex items-center gap-2">
          <AlertCircle size={12} className="shrink-0" />
          Backend unavailable — showing sample analogues. Enter an enquiry ID and click "Find Analogues" once the API is running.
        </div>
      )}
      {error && (
        <div className="alert-error flex items-center gap-2">
          <AlertCircle size={12} className="shrink-0" />
          {error}
        </div>
      )}

      {/* ── Explainer (engineering / admin) ── */}
      {(role === 'engineering' || role === 'admin') && analogues.length > 0 && (
        <div className="alert-info flex items-start gap-2">
          <Info size={12} className="shrink-0 mt-0.5" />
          <span>
            Similarity is cosine distance on a ~420-dim composite vector (text embedding + category + region + sector one-hots).
            Higher similarity = more weight in M1/M3/M4 analogue features.
          </span>
        </div>
      )}

      {/* ── Summary stats ── */}
      {analogues.length > 0 && !loading && (
        <SummaryStats analogues={analogues} role={role} />
      )}

      {/* ── Table ── */}
      <div className="card overflow-hidden">
        <div className="flex items-center justify-between px-5 sm:px-6 py-4 border-b border-light-border dark:border-dark-border">
          <div className="flex items-center gap-2">
            <div className="status-dot" />
            <span className="font-mono text-xs text-gray-400">
              {loading ? 'Searching index…' : `${analogues.length} analogue${analogues.length !== 1 ? 's' : ''}`}
            </span>
          </div>
          <button
            onClick={() => fetchSimilar(enquiryId || inputVal)}
            disabled={loading || (!enquiryId && !inputVal)}
            className="btn-ghost flex items-center gap-1.5 px-3 py-1.5 text-xs"
          >
            <RefreshCw size={11} className={loading ? 'animate-spin' : ''} /> Refresh
          </button>
        </div>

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
                  Querying FAISS index…
                </div>
              </motion.div>
            ) : analogues.length === 0 ? (
              <motion.div
                key="empty"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="flex flex-col items-center justify-center py-16 gap-3"
              >
                <Layers size={28} className="text-gray-500" />
                <p className="font-mono text-xs text-gray-500">No analogues found. Try a different enquiry ID.</p>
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
                    <th className="pl-5 sm:pl-6 w-8"></th>
                    <th>Rank</th>
                    <th>ID</th>
                    <th>Client</th>
                    <th className="hidden md:table-cell">Category</th>
                    <th className="hidden lg:table-cell">Region</th>
                    <th>Actual Cost</th>
                    {(role === 'engineering' || role === 'admin' || role === 'management') && (
                      <th className="hidden sm:table-cell">Margin</th>
                    )}
                    <th>Outcome</th>
                    <th className="pr-5 sm:pr-6">Similarity</th>
                  </tr>
                </thead>
                <tbody>
                  {analogues.map((row, i) => {
                    const id = row.enquiry_id || String(i)
                    const isOpen = expandedId === id
                    return (
                      <AnimatePresence key={id} mode="sync">
                        <motion.tr
                          initial={{ opacity: 0, y: 6 }}
                          animate={{ opacity: 1, y: 0 }}
                          transition={{ delay: i * 0.04, duration: 0.25 }}
                          onClick={() => toggleRow(id)}
                          className="cursor-pointer"
                        >
                          {/* Expand toggle */}
                          <td className="pl-5 sm:pl-6 w-8">
                            <button className="text-gray-400 hover:text-green transition-colors">
                              {isOpen
                                ? <ChevronUp size={13} />
                                : <ChevronDown size={13} />
                              }
                            </button>
                          </td>

                          {/* Rank */}
                          <td>
                            <span className={`font-mono text-xs tabular-nums ${i === 0 ? 'text-green font-semibold' : 'text-gray-400'}`}>
                              #{i + 1}
                            </span>
                          </td>

                          {/* ID */}
                          <td>
                            <span className="text-green font-mono text-xs">{row.enquiry_id || '—'}</span>
                          </td>

                          {/* Client */}
                          <td>
                            <span className="font-mono text-xs truncate max-w-[130px] block">
                              {row.client_name || '—'}
                            </span>
                          </td>

                          {/* Category */}
                          <td className="hidden md:table-cell">
                            <span className="font-mono text-xs text-gray-400 truncate max-w-[110px] block">
                              {row.product_category?.replace(/Cat_[A-Z]_/, '') || '—'}
                            </span>
                          </td>

                          {/* Region */}
                          <td className="hidden lg:table-cell">
                            <span className="font-mono text-xs text-gray-400">
                              {row.region?.replace(/_/g, ' ') || '—'}
                            </span>
                          </td>

                          {/* Actual cost */}
                          <td>
                            <span className="font-mono text-xs">{fmtCr(row.actual_cost_inr)}</span>
                          </td>

                          {/* Margin — gated */}
                          {(role === 'engineering' || role === 'admin' || role === 'management') && (
                            <td className="hidden sm:table-cell">
                              <span className={`font-mono text-xs tabular-nums ${row.actual_margin_pct != null && row.actual_margin_pct >= 0 ? 'text-green' : 'text-red-400'}`}>
                                {pct(row.actual_margin_pct)}
                              </span>
                            </td>
                          )}

                          {/* Outcome */}
                          <td>
                            <OutcomeBadge outcome={row.project_outcome} />
                          </td>

                          {/* Similarity bar */}
                          <td className="pr-5 sm:pr-6">
                            <SimilarityBar score={row.similarity_score} />
                          </td>
                        </motion.tr>

                        {/* Expanded detail row */}
                        {isOpen && (
                          <ExpandedRow key={`${id}-expanded`} row={row} role={role} />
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

      {/* ── Loss rate insight (management / admin / engineering) ── */}
      {analogues.length >= 3 && !loading && (role === 'management' || role === 'engineering' || role === 'admin') && (() => {
        const lossCount = analogues.filter(a => a.project_outcome === 'loss').length
        const lossRate  = (lossCount / analogues.length) * 100
        if (lossRate === 0) return null
        return (
          <div className={lossRate >= 30 ? 'alert-error' : 'alert-warn'} style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
            <AlertCircle size={12} style={{ flexShrink: 0, marginTop: 2 }} />
            <span>
              <strong>{Math.round(lossRate)}% of analogues ended in a loss</strong>
              {lossRate >= 30
                ? ' — M4 risk model will likely flag this enquiry as HIGH risk. Review complexity and scope carefully before quoting.'
                : ' — M4 will factor this into the loss probability score.'
              }
            </span>
          </div>
        )
      })()}

    </motion.div>
  )
}