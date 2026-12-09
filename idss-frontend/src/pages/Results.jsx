import { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine
} from 'recharts'
import {
  AlertTriangle, ArrowLeft, CheckCircle, ChevronDown, ChevronUp,
  Clock, Copy, Download, ExternalLink, Info, Layers, Loader2, TrendingUp, TrendingDown,
  Zap, FileText, BarChart2, Shield
} from 'lucide-react'
import html2canvas from 'html2canvas'
import { jsPDF } from 'jspdf'
import { useRole } from '../context/RoleContext'
import { postOverride } from '../api/client'

// ─── helpers ────────────────────────────────────────────────────────────────
const fmt = (n, dec = 0) =>
  n == null ? '—' : new Intl.NumberFormat('en-IN', { maximumFractionDigits: dec }).format(n)
const fmtCr = (n) =>
  n == null ? '—' : `₹${(n / 1e7).toFixed(2)} Cr`
const pct = (n, dec = 1) =>
  n == null ? '—' : `${Number(n).toFixed(dec)}%`

function useCountUp(target, duration = 1200) {
  const [val, setVal] = useState(0)
  useEffect(() => {
    if (!target) return
    const start = performance.now()
    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration)
      const ease = 1 - Math.pow(1 - t, 4)
      setVal(Math.round(target * ease))
      if (t < 1) requestAnimationFrame(tick)
    }
    requestAnimationFrame(tick)
  }, [target, duration])
  return val
}

// ─── sub-components ─────────────────────────────────────────────────────────

function RiskGauge({ probability }) {
  const angle = -135 + (probability / 100) * 270
  const color = probability < 25 ? '#8DC63F' : probability < 60 ? '#F59E0B' : '#EF4444'
  const label = probability < 25 ? 'LOW' : probability < 60 ? 'MEDIUM' : 'HIGH'

  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 200 130" className="w-44 sm:w-52">
        {/* Track */}
        <path d="M 20 110 A 80 80 0 1 1 180 110" fill="none" stroke="rgba(141,198,63,0.08)" strokeWidth="14" strokeLinecap="round" />
        {/* Fill — green → amber → red gradient arc via stroke-dasharray trick */}
        <path d="M 20 110 A 80 80 0 1 1 180 110" fill="none"
          stroke={color} strokeWidth="14" strokeLinecap="round"
          strokeDasharray={`${(probability / 100) * 251.2} 251.2`}
          style={{ transition: 'stroke-dasharray 1.2s cubic-bezier(0.34,1.56,0.64,1), stroke 0.6s' }}
        />
        {/* Needle */}
        <g transform={`rotate(${angle}, 100, 110)`} style={{ transition: 'transform 1.2s cubic-bezier(0.34,1.56,0.64,1)' }}>
        <line x1="100" y1="110" x2="100" y2="62" stroke={color} strokeWidth="2.5" strokeLinecap="round" />


          <circle cx="100" cy="110" r="5" fill={color} />
        </g>
        {/* Center text */}
        <text x="100" y="75" textAnchor="middle" fill={color} fontSize="18" fontFamily="JetBrains Mono" fontWeight="600">
  {Math.round(probability)}%
</text>
        {/* Labels */}
        <text x="14" y="126" fill="#6B7280" fontSize="9" fontFamily="JetBrains Mono">LOW</text>
        <text x="152" y="126" fill="#6B7280" fontSize="9" fontFamily="JetBrains Mono">HIGH</text>
      </svg>
      <span
        className="font-mono text-xs tracking-widest px-3 py-1 rounded-full mt-1"
        style={{ background: `${color}18`, color }}
      >
        {label} RISK
      </span>
    </div>
  )
}

function CostBand({ p10, p50, p90 }) {
  const animatedP50 = useCountUp(p50, 1400)
  return (
    <div className="space-y-3">
      <div className="flex items-end justify-between">
        <div>
          <div className="mono-label mb-1">P50 — Most Likely</div>
          <div className="font-mono text-3xl sm:text-4xl font-semibold text-green leading-none">
            {fmtCr(animatedP50)}
          </div>
          <div className="font-mono text-xs text-gray-400 mt-0.5">₹{fmt(animatedP50)}</div>
        </div>
        <div className="text-right">
          <div className="mono-label mb-0.5">Confidence</div>
          <div className="font-mono text-xs text-green">P10–P90</div>
        </div>
      </div>

      {/* Uncertainty bar */}
      <div className="space-y-1.5 pt-1">
        <div className="relative h-3 rounded-full overflow-hidden bg-dark-surface2 dark:bg-dark-surface2 bg-light-surface2">
          {/* range fill */}
          <div
            className="absolute h-full rounded-full"
            style={{
              left: p10 && p90 ? `${((p10 - p10 * 0.8) / (p90 * 1.2 - p10 * 0.8)) * 100}%` : '10%',
              right: p10 && p90 ? `${100 - ((p90 - p10 * 0.8) / (p90 * 1.2 - p10 * 0.8)) * 100}%` : '10%',
              background: 'rgba(141,198,63,0.25)',
            }}
          />
          {/* P50 tick */}
          <div
            className="absolute w-0.5 h-full bg-green"
            style={{
              left: p10 && p90 ? `${((p50 - p10 * 0.8) / (p90 * 1.2 - p10 * 0.8)) * 100}%` : '50%'
            }}
          />
        </div>
        <div className="flex justify-between font-mono text-xs text-gray-500">
          <span>Optimistic {fmtCr(p10)}</span>
          <span>Pessimistic {fmtCr(p90)}</span>
        </div>
      </div>
    </div>
  )
}

function CostBreakdown({ materials, labour, logistics, overhead }) {
  const total = (materials || 0) + (labour || 0) + (logistics || 0) + (overhead || 0)
  const items = [
    { label: 'Materials', value: materials, color: '#8DC63F' },
    { label: 'Labour', value: labour, color: '#60A5FA' },
    { label: 'Logistics', value: logistics, color: '#F59E0B' },
    { label: 'Overhead', value: overhead, color: '#A78BFA' },
  ]

  return (
    <div className="space-y-2.5 pt-1">
      {items.map(({ label, value, color }) => {
        const w = total > 0 ? ((value || 0) / total) * 100 : 0
        return (
          <div key={label}>
            <div className="flex justify-between font-mono text-xs mb-1">
              <span className="text-gray-400">{label}</span>
              <span style={{ color }}>{fmtCr(value)}</span>
            </div>
            <div className="h-1.5 rounded-full bg-light-surface2 dark:bg-dark-surface2 overflow-hidden">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${w}%` }}
                transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1], delay: 0.2 }}
                className="h-full rounded-full"
                style={{ background: color }}
              />
            </div>
          </div>
        )
      })}
    </div>
  )
}

function CashFlowChart({ data, wcWarning }) {
  if (!data || data.length === 0) {
    return (
      <div className="h-48 flex items-center justify-center">
        <p className="font-mono text-xs text-gray-500">No cash flow data available</p>
      </div>
    )
  }

  const CustomTooltip = ({ active, payload, label }) => {
    if (!active || !payload?.length) return null
    return (
      <div className="card px-3 py-2 text-xs font-mono space-y-0.5 shadow-xl">
        <div className="text-gray-400 mb-1">Week {label}</div>
        {payload.map((p) => (
          <div key={p.dataKey} style={{ color: p.color }}>
            {p.name}: {fmtCr(p.value)}
          </div>
        ))}
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {wcWarning && (
        <div className="alert-warn flex items-center gap-2">
          <AlertTriangle size={12} className="shrink-0" />
          Working capital dips below ₹50L — finance reserves may be needed
        </div>
      )}
      <ResponsiveContainer width="100%" height={200}>
        <AreaChart data={data} margin={{ top: 4, right: 4, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="gradP50" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#8DC63F" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#8DC63F" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="gradBand" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#8DC63F" stopOpacity={0.08} />
              <stop offset="95%" stopColor="#8DC63F" stopOpacity={0} />
            </linearGradient>
          </defs>
          <XAxis dataKey="week" tick={{ fontFamily: 'JetBrains Mono', fontSize: 10, fill: '#6B7280' }}
            tickLine={false} axisLine={false} interval="preserveStartEnd" />
          <YAxis tickFormatter={(v) => `${(v / 1e7).toFixed(1)}Cr`}
            tick={{ fontFamily: 'JetBrains Mono', fontSize: 10, fill: '#6B7280' }}
            tickLine={false} axisLine={false} width={52} />
          <Tooltip content={<CustomTooltip />} />
          <ReferenceLine y={0} stroke="rgba(239,68,68,0.4)" strokeDasharray="4 4" />
          {/* P10-P90 band */}
          <Area type="monotone" dataKey="net_cash_p90" name="P90 (pessimistic)"
            stroke="none" fill="url(#gradBand)" />
          <Area type="monotone" dataKey="net_cash_p10" name="P10 (optimistic)"
            stroke="none" fill="none" />
          {/* P50 line */}
          <Area type="monotone" dataKey="net_cash_p50" name="P50 (likely)"
            stroke="#8DC63F" strokeWidth={2} fill="url(#gradP50)" dot={false} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

function ShapSection({ role, shap_top3, shap_full }) {
  if (role === 'sales') return null

  if (role === 'management') {
    if (!shap_top3?.length) return null
    return (
      <div className="space-y-2">
        {shap_top3.map((line, i) => (
          <div key={i} className="flex items-start gap-2.5 font-mono text-xs text-gray-300">
            <span className="text-green shrink-0 mt-0.5">{i + 1}.</span>
            <span>{line}</span>
          </div>
        ))}
      </div>
    )
  }

  // engineering / admin — waterfall
  if (!shap_full) return <p className="font-mono text-xs text-gray-500">SHAP data not available</p>

  const entries = Object.entries(shap_full)
    .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
    .slice(0, 8)
  const maxAbs = Math.max(...entries.map(([, v]) => Math.abs(v)))

  return (
    <div className="space-y-2">
      {entries.map(([feat, val]) => {
        const pos = val >= 0
        const w = maxAbs > 0 ? (Math.abs(val) / maxAbs) * 100 : 0
        return (
          <div key={feat} className="grid grid-cols-[1fr_auto] gap-2 items-center">
            <div>
              <div className="font-mono text-xs text-gray-400 mb-0.5 truncate">{feat.replace(/_/g, ' ')}</div>
              <div className="h-1.5 rounded-full bg-light-surface2 dark:bg-dark-surface2 overflow-hidden">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${w}%` }}
                  transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
                  className="h-full rounded-full"
                  style={{ background: pos ? '#8DC63F' : '#EF4444' }}
                />
              </div>
            </div>
            <span className={`font-mono text-xs tabular-nums ${pos ? 'text-green' : 'text-red-400'}`}>
              {pos ? '+' : ''}{val.toFixed(3)}
            </span>
          </div>
        )
      })}
    </div>
  )
}

function AnaloguePill({ project_outcome }) {
  const map = {
    profit: 'badge-green',
    loss: 'badge-red',
    breakeven: 'badge-amber',
  }
  return <span className={map[project_outcome] || 'badge-muted'}>{project_outcome || 'unknown'}</span>
}

function FallbackBanner({ flags }) {
  if (!flags || Object.keys(flags).length === 0) return null
  const active = Object.entries(flags).filter(([, v]) => v)
  if (!active.length) return null

  return (
    <div className="alert-warn flex items-start gap-2 mb-4">
      <Info size={12} className="shrink-0 mt-0.5" />
      <div>
        <span className="font-semibold">Fallback mode active — </span>
        {active.map(([k]) => (
          <span key={k} className="inline-block mr-1 px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-300 text-xs font-mono">{k}</span>
        ))}
      </div>
    </div>
  )
}

function SourceBadge({ fallback }) {
  return fallback ? (
    <span className="inline-flex items-center gap-1 font-mono text-[9px] px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-400 uppercase tracking-wider ml-2">
      ● Fallback
    </span>
  ) : (
    <span className="inline-flex items-center gap-1 font-mono text-[9px] px-1.5 py-0.5 rounded bg-green-dim text-green uppercase tracking-wider ml-2">
      ● Model
    </span>
  )
}

function Section({ title, eyebrow, children, defaultOpen = true }) {
  const [open, setOpen] = useState(defaultOpen)
  return (
    <div className="card overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between px-5 sm:px-6 py-4 text-left"
      >
        <div>
          <div className="mono-label text-green mb-0.5">{eyebrow}</div>
          <div className="font-display font-bold text-sm text-dark-bg dark:text-gray-100">{title}</div>
        </div>
        {open ? <ChevronUp size={14} className="text-gray-400" /> : <ChevronDown size={14} className="text-gray-400" />}
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            key="content"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
            className="overflow-hidden"
          >
            <div className="px-5 sm:px-6 pb-5">{children}</div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

// ─── main page ───────────────────────────────────────────────────────────────
export default function Results() {
  const navigate = useNavigate()
  const { role, can } = useRole()
  const [result, setResult] = useState(null)
  const [noData, setNoData] = useState(false)
  const [exporting, setExporting] = useState(false)
  const exportRef = useRef(null)
  const today = new Date().toISOString().split('T')[0]

  const isFallback = (flag) => {
    if (!result?.fallback_flags) return false
    const f = result.fallback_flags
    if (Array.isArray(f)) return f.includes(flag)
    if (typeof f === 'object') return !!f[flag]
    return false
  }

  const handleExportPDF = async () => {
    if (!exportRef.current || exporting) return
    setExporting(true)
    try {
      const el = exportRef.current
      const canvas = await html2canvas(el, {
        scale: 2, useCORS: true, logging: false, backgroundColor: null,
      })
      const imgData = canvas.toDataURL('image/png')
      const pdf = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' })
      const pageW = pdf.internal.pageSize.getWidth()
      const pageH = pdf.internal.pageSize.getHeight()
      const imgW  = pageW
      const imgH  = (canvas.height * pageW) / canvas.width
      let heightLeft = imgH
      let pos = 0
      pdf.addImage(imgData, 'PNG', 0, 0, imgW, imgH)
      heightLeft -= pageH
      while (heightLeft > 0) {
        pos = heightLeft - imgH
        pdf.addPage()
        pdf.addImage(imgData, 'PNG', 0, pos, imgW, imgH)
        heightLeft -= pageH
      }
      pdf.save(`IDSS_${enquiryId}_Report.pdf`)
    } catch (err) {
      console.error('PDF export failed:', err)
    } finally {
      setExporting(false)
    }
  }

  useEffect(() => {
    const raw = sessionStorage.getItem('idss-last-result')
    if (!raw) { setNoData(true); return }
    try { setResult(JSON.parse(raw)) }
    catch { setNoData(true) }
  }, [])

  if (noData) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] gap-4">
        <div className="card p-8 text-center max-w-sm">
          <FileText size={32} className="text-gray-500 mx-auto mb-3" />
          <p className="font-display font-bold text-dark-bg dark:text-gray-100 mb-1">No result to display</p>
          <p className="font-mono text-xs text-gray-500 mb-4">Submit an enquiry first to see predictions here.</p>
          <button onClick={() => navigate('/enquiry')} className="btn-primary px-6 py-2.5">
            New Enquiry
          </button>
        </div>
      </div>
    )
  }

  if (!result) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="page-header mb-4">
          <div className="h-3 w-24 bg-light-surface2 dark:bg-dark-surface2 rounded mb-3" />
          <div className="h-8 w-64 bg-light-surface2 dark:bg-dark-surface2 rounded mb-2" />
          <div className="h-3 w-40 bg-light-surface2 dark:bg-dark-surface2 rounded" />
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="card p-6 space-y-4">
            <div className="h-3 w-32 bg-light-surface2 dark:bg-dark-surface2 rounded" />
            <div className="h-10 w-48 bg-light-surface2 dark:bg-dark-surface2 rounded" />
            <div className="h-3 w-full bg-light-surface2 dark:bg-dark-surface2 rounded" />
            <div className="h-3 w-3/4 bg-light-surface2 dark:bg-dark-surface2 rounded" />
          </div>
          <div className="card p-6 flex flex-col items-center gap-4">
            <div className="w-44 h-32 bg-light-surface2 dark:bg-dark-surface2 rounded-full" />
            <div className="h-6 w-24 bg-light-surface2 dark:bg-dark-surface2 rounded-full" />
          </div>
        </div>
        <div className="card p-6">
          <div className="h-3 w-32 bg-light-surface2 dark:bg-dark-surface2 rounded mb-4" />
          <div className="grid grid-cols-3 gap-4">
            {[0,1,2].map(i => (
              <div key={i} className="stat-card text-center">
                <div className="h-3 w-20 bg-light-surface2 dark:bg-dark-surface2 rounded mx-auto mb-3" />
                <div className="h-8 w-16 bg-light-surface2 dark:bg-dark-surface2 rounded mx-auto" />
              </div>
            ))}
          </div>
        </div>
      </div>
    )
  }

  // Pull fields — handle both flat and nested API responses
  // AFTER — correct mapping matching actual API response:
const cost      = result.cost      || {}
const margin    = result.margin    || {}
const risk      = result.risk      || {}
const shap      = result.shap      || {}

const costP10       = cost.total_p10_inr
const costP50       = cost.total_p50_inr
const costP90       = cost.total_p90_inr
const costMaterials = cost.materials_inr
const costLabour    = cost.labour_inr
const costLogistics = cost.logistics_inr
const costOverhead  = cost.overhead_inr

const cashflowData  = result.cash_flow ?? []
const wcWarning     = result.wc_warning ?? false

const margP10   = margin.margin_p10
const margP50   = margin.margin_p50
const margP90   = margin.margin_p90
const margIndia = margin.margin_india_p50

const lossProb  = (risk.loss_probability ?? 0) * 100
const riskLabel = risk.risk_label ?? '—'
const shapTop3  = shap.top3_drivers  ?? []
const shapFull  = shap.full_shap_json ?? null
const analogues = result.analogues ?? []
const fallbacks = result.fallback_flags ?? []
const enquiryId = result.enquiry_id ?? '—'
const runtime   = result.runtime_seconds ?? null

  const parsedCashflow = typeof cashflowData === 'string' ? (() => { try { return JSON.parse(cashflowData) } catch { return [] } })() : cashflowData

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
      className="space-y-4"
    >
      {/* ── Header ── */}
      <div className="page-header mb-4">
        <div className="flex items-start justify-between flex-wrap gap-3">
          <div>
            <div className="page-eyebrow">○ Analysis Complete</div>
            <h1 className="page-title">Prediction Results</h1>
            <p className="page-sub font-mono text-xs mt-1">
              {enquiryId}
              {runtime != null && <span className="ml-3 text-gray-500">· {Number(runtime).toFixed(2)}s</span>}
            </p>
          </div>
          <div className="flex items-center gap-2 mt-1">
            <button
              onClick={() => navigate('/enquiry')}
              className="btn-ghost flex items-center gap-1.5 px-4 py-2 text-xs"
            >
              <ArrowLeft size={12} /> New Enquiry
            </button>
            <button
              onClick={handleExportPDF}
              disabled={exporting}
              className="btn-ghost flex items-center gap-1.5 px-4 py-2 text-xs disabled:opacity-50"
            >
              {exporting
                ? <><Loader2 size={12} className="animate-spin" /> Exporting...</>
                : <><Download size={12} /> Export PDF</>
              }
            </button>
            <button
              onClick={() => {
                const reuse = {
                  enquiry_id: enquiryId,
                  client_name: result.client_name || '',
                  project_description: result.project_description || '',
                  product_category: result.product_category || 'Cat_A_Valves',
                  region: result.region || 'North_India',
                  sales_stage: result.sales_stage || 'Proposal',
                  channel: result.channel || 'Direct',
                  enquiry_date: today,
                  quote_date: today,
                  probability_tier: result.probability_tier || 'Medium',
                  win_probability_pct: result.win_probability_pct || 50,
                  quoted_value: result.quoted_value || 1000000,
                  currency_overall: result.currency_overall || 'INR',
                  total_sales_value_overall: result.total_sales_value_overall || 1000000,
                  fx_rate_overall: result.fx_rate_overall || 1,
                  currency_india: result.currency_india || 'INR',
                  total_sales_value_india: result.total_sales_value_india || 1000000,
                  fx_rate_india: result.fx_rate_india || 1,
                  india_share_pct: result.india_share_pct || 100,
                }
                sessionStorage.setItem('idss-reuse-enquiry', JSON.stringify(reuse))
                navigate('/enquiry')
              }}
              className="btn-ghost flex items-center gap-1.5 px-4 py-2 text-xs"
            >
              <Copy size={12} /> Reuse as Template
            </button>
            {can('override') && (
              <button
                onClick={() => navigate('/override')}
                className="btn-ghost flex items-center gap-1.5 px-4 py-2 text-xs border border-green/30 text-green hover:bg-green-dim"
              >
                <FileText size={12} /> Override
              </button>
            )}
          </div>
        </div>
      </div>

      {/* ── Fallback banner ── */}
      <FallbackBanner flags={fallbacks} />

      <div ref={exportRef} className="space-y-4">

      {/* ── Hero row: Cost + Risk ── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">

        {/* Cost card */}
        <Section eyebrow={<>M1 · Cost Intelligence <SourceBadge fallback={isFallback('m1_fallback_retrieval')} /></>} title="Cost Estimate (INR)" defaultOpen>
          <CostBand p10={costP10} p50={costP50} p90={costP90} />

          {can('view_full_cost') && (costMaterials || costLabour || costLogistics || costOverhead) && (
            <div className="mt-5 pt-4 border-t border-light-border dark:border-dark-border">
              <div className="mono-label mb-3">Component Breakdown</div>
              <CostBreakdown
                materials={costMaterials}
                labour={costLabour}
                logistics={costLogistics}
                overhead={costOverhead}
              />
            </div>
          )}

          {role === 'sales' && (
            <div className="mt-4 pt-4 border-t border-light-border dark:border-dark-border">
              <div className="flex items-center gap-2">
                <span className={`badge ${costP50 < (costP90 * 0.8) ? 'badge-green' : 'badge-amber'}`}>
                  {costP50 < (costP90 * 0.8) ? 'Optimistic Range' : 'Moderate Range'}
                </span>
              </div>
            </div>
          )}
        </Section>

        {/* Risk card */}
        <Section eyebrow="M4 · Loss Probability" title="Financial Risk Assessment" defaultOpen>
          <div className="flex flex-col items-center gap-4">
            <RiskGauge probability={lossProb ?? 0} />

            {can('view_risk_full') ? (
              <div className="w-full grid grid-cols-3 gap-2 text-center">
                {[
                  { label: 'Loss Prob.', val: pct(lossProb) },
                  { label: 'Risk Band', val: riskLabel },
                  { label: 'Win Prob.', val: pct(result.win_probability_pct) },
                ].map(({ label, val }) => (
                  <div key={label} className="stat-card text-center">
                    <div className="stat-label">{label}</div>
                    <div className="font-mono text-sm font-medium text-dark-bg dark:text-gray-100">{val}</div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="badge" style={{
                background: lossProb < 25 ? 'rgba(141,198,63,0.12)' : lossProb < 60 ? 'rgba(245,158,11,0.12)' : 'rgba(239,68,68,0.12)',
                color: lossProb < 25 ? '#8DC63F' : lossProb < 60 ? '#F59E0B' : '#EF4444',
              }}>
                {riskLabel} RISK
              </div>
            )}
          </div>
        </Section>
      </div>

      {/* ── Margin row ── */}
      {(can('view_full_cost') || can('view_margin')) && (
        <Section eyebrow={<>M3 · Margin Forecast <SourceBadge fallback={isFallback('m1_fallback_retrieval')} /></>} title="Projected Margin %" defaultOpen>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {[
              { label: 'P10 — Optimistic', val: margP10, muted: true },
              { label: 'P50 — Most Likely', val: margP50, highlight: true },
              { label: 'P90 — Pessimistic', val: margP90, muted: true },
            ].map(({ label, val, highlight, muted }) => (
              <div key={label} className="stat-card text-center">
                <div className="stat-label">{label}</div>
                <div className={`font-mono text-2xl font-semibold ${highlight ? 'text-green' : muted ? 'text-gray-400' : 'text-gray-300'}`}>
                  {pct(val)}
                </div>
              </div>
            ))}
          </div>

          {can('view_full_cost') && margIndia != null && (
            <div className="mt-4 pt-4 border-t border-light-border dark:border-dark-border">
              <div className="mono-label mb-2">India-Specific Margin (P50)</div>
              <div className="font-mono text-xl text-green">{pct(margIndia)}</div>
            </div>
          )}
        </Section>
      )}

      {/* ── Cash flow ── */}
      {can('view_cashflow') && (
        <Section eyebrow={<>M2 · Cash Flow <SourceBadge fallback={isFallback('m2_fallback_template')} /></>} title="Weekly Cash Flow Projection" defaultOpen>
          <CashFlowChart data={parsedCashflow} wcWarning={wcWarning} />
        </Section>
      )}

      {/* ── SHAP ── */}
      {(can('view_shap') || can('view_top3_shap')) && (
        <Section eyebrow="Explainability · SHAP" title="What Drove This Prediction" defaultOpen>
          {role === 'management'
            ? <ShapSection role="management" shap_top3={shapTop3} />
            : <ShapSection role={role} shap_top3={shapTop3} shap_full={shapFull} />
          }
        </Section>
      )}

      {/* ── Analogues ── */}
      {can('view_analogues') && analogues.length > 0 && (
        <Section eyebrow="Retrieval · FAISS" title={`Top ${analogues.length} Similar Historical Projects`} defaultOpen={false}>
          <div className="overflow-x-auto -mx-1">
            <table className="data-table min-w-full">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Client</th>
                  <th>Category</th>
                  <th>Region</th>
                  <th>Actual Cost</th>
                  <th>Margin</th>
                  <th>Outcome</th>
                  <th>Similarity</th>
                </tr>
              </thead>
              <tbody>
                {analogues.map((a, i) => (
                  <tr key={a.enquiry_id || i}>
                    <td className="text-green">{a.enquiry_id || '—'}</td>
                    <td className="truncate max-w-[120px]">{a.client_name || '—'}</td>
                    <td>{a.product_category || '—'}</td>
                    <td>{a.region || '—'}</td>
                    <td>{a.actual_cost_inr != null ? fmtCr(a.actual_cost_inr) : '—'}</td>
                    <td>{a.actual_margin_pct != null ? pct(a.actual_margin_pct) : '—'}</td>
                    <td><AnaloguePill project_outcome={a.project_outcome} /></td>
                    <td>{a.similarity_score != null ? pct(a.similarity_score * 100, 0) : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Section>
      )}

      {/* ── Admin metadata ── */}
      {role === 'admin' && (
        <Section eyebrow="Admin · Metadata" title="Raw Prediction Metadata" defaultOpen={false}>
          <pre className="font-mono text-xs text-gray-400 overflow-x-auto whitespace-pre-wrap leading-relaxed">
            {JSON.stringify(result, null, 2)}
          </pre>
        </Section>
      )}

      </div>

    </motion.div>
  )
}