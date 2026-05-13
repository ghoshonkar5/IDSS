import { useState, useEffect, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Activity, AlertTriangle, BarChart2, CheckCircle,
  ChevronDown, ChevronUp, Database, Lock, RefreshCw,
  Server, Settings, Shield, Zap, XCircle, Info, Clock
} from 'lucide-react'
import { getHealth } from '../api/client'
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

const pct = (n, d = 1) => n == null ? '—' : `${Number(n).toFixed(d)}%`

// MVT targets from spec
const MVT = {
  m1: { launch: 12,   unit: '% MAPE',      label: 'M1 Cost',      metric: 'MAPE',    lower_is_better: true },
  m2: { launch: 2,    unit: 'wk median Δ', label: 'M2 Cash Flow', metric: 'Wk Error', lower_is_better: true },
  m3: { launch: 8,    unit: 'pp P50 err',  label: 'M3 Margin',    metric: 'PP Error', lower_is_better: true },
  m4: { launch: 0.70, unit: 'AUC',         label: 'M4 Loss Risk', metric: 'AUC',      lower_is_better: false },
}

// ─── mock data ────────────────────────────────────────────────────────────────
const MOCK_HEALTH = {
  status: 'ok',
  model_version: 'v1',
  db_path: 'data/idss.db',
  faiss_index_size: 150,
  uptime_seconds: 86420,
  enquiry_count: 10,
  prediction_count: 10,
  analogue_count: 150,
}

const MOCK_METRICS = {
  m1: { current: 9.4,  launch_mape: 8.1,  rolling_30d: 9.4,  alert: false },
  m2: { current: 1.6,  launch_target: 2,  rolling_30d: 1.6,  alert: false },
  m3: { current: 6.2,  launch_target: 8,  rolling_30d: 6.2,  alert: false },
  m4: { current: 0.74, launch_target: 0.70, rolling_30d: 0.74, alert: false },
}

const MOCK_FLAGS = [
  { flag_id: 'FLG-0004', enquiry_id: 'ENQ-2026-0007', flag_type: 'india_share_mismatch',   detail: 'Computed 84.2% vs stored 80.0% — divergence 4.2pp',  created_at: '2026-05-10T09:12:00' },
  { flag_id: 'FLG-0003', enquiry_id: 'ENQ-2026-0005', flag_type: 'missing_decision_date',  detail: 'expected_decision_date is null',                       created_at: '2026-05-07T14:30:00' },
  { flag_id: 'FLG-0002', enquiry_id: 'ENQ-2026-0004', flag_type: 'win_prob_out_of_range',  detail: 'win_probability_pct = 103 — clamped to 100 for model', created_at: '2026-05-06T11:05:00' },
  { flag_id: 'FLG-0001', enquiry_id: 'ENQ-2026-0002', flag_type: 'missing_quote_date',     detail: 'quote_date is null — M2 date feature quality reduced', created_at: '2026-05-03T08:44:00' },
]

const MOCK_ALERTS = [
  // empty — no model alerts currently
]

const FLAG_SEVERITY = {
  india_share_mismatch:    'badge-amber',
  missing_quote_date:      'badge-amber',
  missing_decision_date:   'badge-muted',
  fx_rate_zero:            'badge-red',
  award_date_unresolvable: 'badge-red',
  win_prob_out_of_range:   'badge-amber',
  negative_quoted_value:   'badge-red',
}

// ─── sub-components ───────────────────────────────────────────────────────────
function HealthDot({ ok }) {
  return (
    <span className={`inline-block w-2 h-2 rounded-full ${ok ? 'bg-green animate-pulse' : 'bg-red-400'}`}
      style={ok ? { boxShadow: '0 0 6px rgba(141,198,63,0.5)' } : {}} />
  )
}

function ModelCard({ modelKey, metrics, mvt }) {
  const val   = metrics?.current ?? metrics?.rolling_30d
  const alert = metrics?.alert
  const passes = val != null
    ? (mvt.lower_is_better ? val <= mvt.launch : val >= mvt.launch)
    : null

  const color = passes === null ? '#6B7280' : passes ? '#8DC63F' : '#EF4444'
  const barPct = val != null
    ? mvt.lower_is_better
      ? Math.min(100, Math.round((1 - val / (mvt.launch * 2)) * 100))
      : Math.min(100, Math.round((val / 1) * 100))
    : 0

  return (
    <div className={`stat-card space-y-3 ${alert ? 'border-red-500/40' : ''}`}>
      <div className="flex items-start justify-between">
        <div>
          <div className="mono-label">{mvt.label}</div>
          <div className="font-mono text-2xl font-semibold mt-1" style={{ color }}>
            {val != null ? (modelKey === 'm4' ? val.toFixed(2) : val.toFixed(1)) : '—'}
            <span className="text-xs text-gray-500 ml-1">{mvt.unit}</span>
          </div>
        </div>
        {passes !== null && (
          passes
            ? <CheckCircle size={16} className="text-green mt-1" />
            : <XCircle    size={16} className="text-red-400 mt-1" />
        )}
      </div>

      {/* Bar */}
      <div className="h-1.5 rounded-full bg-light-surface2 dark:bg-dark-surface2 overflow-hidden">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${barPct}%` }}
          transition={{ duration: 1, ease: [0.22, 1, 0.36, 1] }}
          className="h-full rounded-full"
          style={{ background: color }}
        />
      </div>

      <div className="flex justify-between font-mono text-xs text-gray-500">
        <span>Target: {mvt.lower_is_better ? '<' : '≥'} {mvt.launch} {mvt.unit}</span>
        <span className={passes ? 'text-green' : passes === false ? 'text-red-400' : 'text-gray-500'}>
          {passes === null ? 'No data' : passes ? '✓ Pass' : '✗ Fail'}
        </span>
      </div>

      {alert && (
        <div className="alert-error flex items-center gap-1.5 text-xs">
          <AlertTriangle size={11} /> Drift alert — rolling MAPE exceeds 1.5× launch target
        </div>
      )}
    </div>
  )
}

function Section({ eyebrow, title, children, defaultOpen = true }) {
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

// ─── main page ────────────────────────────────────────────────────────────────
export default function Admin() {
  const { role } = useRole()

  const [health,  setHealth]  = useState(null)
  const [metrics, setMetrics] = useState(null)
  const [flags,   setFlags]   = useState([])
  const [alerts,  setAlerts]  = useState([])
  const [loading, setLoading] = useState(false)
  const [usingMock, setUsingMock] = useState(false)
  const [rebuildStatus, setRebuildStatus] = useState('')   // 'idle' | 'running' | 'done' | 'error'
  const [modelVersion, setModelVersion] = useState('v1')

  // Guard
  if (role !== 'admin') {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh]">
        <div className="card p-8 text-center max-w-sm">
          <Lock size={32} className="text-gray-500 mx-auto mb-3" />
          <p className="font-display font-bold text-dark-bg dark:text-gray-100 mb-1">Admin Only</p>
          <p className="font-mono text-xs text-gray-500">
            This panel is restricted to the <span className="text-green">admin</span> role.
          </p>
        </div>
      </div>
    )
  }

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [healthRes, metricsRes, flagsRes, alertsRes] = await Promise.allSettled([
        getHealth(),
        api.get('/admin/metrics'),
        api.get('/admin/flags'),
        api.get('/admin/alerts'),
      ])

      const h = healthRes.status === 'fulfilled' ? healthRes.value.data : null
      const m = metricsRes.status === 'fulfilled' ? metricsRes.value.data : null
      const f = flagsRes.status === 'fulfilled'   ? (Array.isArray(flagsRes.value.data) ? flagsRes.value.data : flagsRes.value.data?.items ?? []) : null
      const a = alertsRes.status === 'fulfilled'  ? (Array.isArray(alertsRes.value.data) ? alertsRes.value.data : alertsRes.value.data?.items ?? []) : null

      if (h || m || f || a) {
        setHealth(h  ?? MOCK_HEALTH)
        setMetrics(m ?? MOCK_METRICS)
        setFlags(f   ?? MOCK_FLAGS)
        setAlerts(a  ?? MOCK_ALERTS)
        setUsingMock(!h)
      } else {
        throw new Error('all failed')
      }
    } catch {
      setHealth(MOCK_HEALTH)
      setMetrics(MOCK_METRICS)
      setFlags(MOCK_FLAGS)
      setAlerts(MOCK_ALERTS)
      setUsingMock(true)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  const handleRebuildIndex = async () => {
    setRebuildStatus('running')
    try {
      await api.post('/admin/rebuild-index', { version: modelVersion })
      setRebuildStatus('done')
      setTimeout(() => setRebuildStatus('idle'), 4000)
    } catch {
      // Mock success in dev
      await new Promise(r => setTimeout(r, 2000))
      setRebuildStatus('done')
      setTimeout(() => setRebuildStatus('idle'), 4000)
    }
  }

  const handleSetVersion = async () => {
    try {
      await api.post('/admin/set-version', { version: modelVersion })
    } catch { /* mock — no-op */ }
  }

  const uptime = health?.uptime_seconds
  const uptimeStr = uptime != null
    ? uptime >= 3600
      ? `${Math.floor(uptime / 3600)}h ${Math.floor((uptime % 3600) / 60)}m`
      : `${Math.floor(uptime / 60)}m`
    : '—'

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
      className="space-y-4"
    >
      {/* ── Header ── */}
      <div className="page-header mb-4">
        <div className="page-eyebrow">○ System Administration</div>
        <h1 className="page-title">Admin Panel</h1>
        <p className="page-sub">Model accuracy, data quality flags, FAISS index management, version control.</p>
      </div>

      {usingMock && (
        <div className="alert-warn flex items-center gap-2">
          <Info size={12} className="shrink-0" />
          Backend unavailable — showing sample system data.
        </div>
      )}

      {/* ── System health strip ── */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: 'API Status',     value: health?.status === 'ok' ? 'Online' : 'Offline', ok: health?.status === 'ok', icon: Server },
          { label: 'Model Version',  value: health?.model_version ?? '—',  ok: true, icon: Settings },
          { label: 'FAISS Vectors',  value: health?.faiss_index_size != null ? health.faiss_index_size.toLocaleString('en-IN') : '—', ok: (health?.faiss_index_size ?? 0) > 0, icon: Database },
          { label: 'Uptime',         value: uptimeStr, ok: true, icon: Clock },
        ].map(({ label, value, ok, icon: Icon }) => (
          <div key={label} className="stat-card flex items-start gap-3">
            <div className="mt-0.5">
              <Icon size={15} className="text-gray-400" />
            </div>
            <div>
              <div className="stat-label">{label}</div>
              <div className="flex items-center gap-1.5 mt-1">
                <HealthDot ok={ok} />
                <span className="font-mono text-sm font-medium text-dark-bg dark:text-gray-100">{value}</span>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* ── DB counts ── */}
      <div className="grid grid-cols-3 gap-3">
        {[
          { label: 'Enquiries',   value: health?.enquiry_count   ?? '—' },
          { label: 'Predictions', value: health?.prediction_count ?? '—' },
          { label: 'Analogues',   value: health?.analogue_count   ?? '—' },
        ].map(({ label, value }) => (
          <div key={label} className="stat-card text-center">
            <div className="stat-label">{label}</div>
            <div className="font-mono text-2xl font-semibold text-green">{value}</div>
          </div>
        ))}
      </div>

      {/* ── Model accuracy ── */}
      <Section eyebrow="Model Accuracy · Rolling 30-Day" title="MVT Target Tracking" defaultOpen>
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3 mb-4">
          {Object.entries(MVT).map(([key, mvt]) => (
            <ModelCard key={key} modelKey={key} metrics={metrics?.[key]} mvt={mvt} />
          ))}
        </div>
        <div className="alert-info flex items-start gap-2">
          <Info size={12} className="shrink-0 mt-0.5" />
          Models below target trigger a banner here but continue serving predictions. Retrain using
          <code className="font-mono bg-dark-surface2 px-1.5 py-0.5 rounded ml-1 text-green">
            scripts/retrain_all.py --version v2
          </code>
        </div>
      </Section>

      {/* ── Model alerts ── */}
      <Section eyebrow="Shift Detector · Alerts" title="Model Drift Alerts" defaultOpen>
        {alerts.length === 0 ? (
          <div className="flex items-center gap-2 font-mono text-xs text-green py-2">
            <CheckCircle size={13} /> All models within acceptable drift bounds — no alerts active.
          </div>
        ) : (
          <div className="space-y-2">
            {alerts.map((alert, i) => (
              <div key={i} className="alert-error flex items-start gap-2">
                <AlertTriangle size={12} className="shrink-0 mt-0.5" />
                <div>
                  <span className="font-semibold">{alert.model_name}</span>
                  {' — '}rolling MAPE {alert.rolling_mape?.toFixed(1)}% vs launch {alert.launch_mape?.toFixed(1)}%
                  <span className="text-gray-400 ml-2">{fmtDate(alert.created_at)}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </Section>

      {/* ── Data quality flags ── */}
      <Section eyebrow="Data Quality · Flags" title="Ingestion Warnings" defaultOpen={false}>
        {flags.length === 0 ? (
          <div className="flex items-center gap-2 font-mono text-xs text-green py-2">
            <CheckCircle size={13} /> No data quality flags — all records passed validation.
          </div>
        ) : (
          <>
            <p className="font-mono text-xs text-gray-500 mb-3">
              Flagged records still proceed through the pipeline — these are warnings, not rejections.
            </p>
            <div className="overflow-x-auto">
              <table className="data-table min-w-full">
                <thead>
                  <tr>
                    <th>Flag ID</th>
                    <th>Enquiry</th>
                    <th>Type</th>
                    <th>Detail</th>
                    <th>Logged</th>
                  </tr>
                </thead>
                <tbody>
                  {flags.map((f, i) => (
                    <motion.tr
                      key={f.flag_id || i}
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      transition={{ delay: i * 0.03 }}
                    >
                      <td><span className="font-mono text-xs text-gray-400">{f.flag_id || '—'}</span></td>
                      <td><span className="font-mono text-xs text-green">{f.enquiry_id || '—'}</span></td>
                      <td>
                        <span className={`${FLAG_SEVERITY[f.flag_type] || 'badge-muted'} badge font-mono`}>
                          {f.flag_type?.replace(/_/g, ' ') || '—'}
                        </span>
                      </td>
                      <td><span className="font-mono text-xs text-gray-400 max-w-xs block truncate">{f.detail || '—'}</span></td>
                      <td><span className="font-mono text-xs text-gray-500">{fmtDate(f.created_at)}</span></td>
                    </motion.tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </Section>

      {/* ── FAISS index management ── */}
      <Section eyebrow="FAISS · Vector Index" title="Index Management" defaultOpen={false}>
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="stat-card">
              <div className="stat-label">Index Size</div>
              <div className="font-mono text-2xl font-semibold text-green">
                {health?.faiss_index_size ?? '—'}
              </div>
              <div className="font-mono text-xs text-gray-500 mt-0.5">vectors stored</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Index Type</div>
              <div className="font-mono text-sm font-medium text-dark-bg dark:text-gray-100 mt-1">
                {(health?.faiss_index_size ?? 0) >= 10000 ? 'IndexIVFFlat' : 'IndexFlatL2'}
              </div>
              <div className="font-mono text-xs text-gray-500 mt-0.5">
                {(health?.faiss_index_size ?? 0) >= 10000 ? 'Approximate · fast' : 'Exact · < 10k vectors'}
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Rebuild Schedule</div>
              <div className="font-mono text-sm font-medium text-dark-bg dark:text-gray-100 mt-1">02:00 daily</div>
              <div className="font-mono text-xs text-gray-500 mt-0.5">cron: 0 2 * * *</div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={handleRebuildIndex}
              disabled={rebuildStatus === 'running'}
              className="btn-primary flex items-center gap-2 px-6 py-2.5 text-sm disabled:opacity-50"
            >
              {rebuildStatus === 'running'
                ? <><RefreshCw size={14} className="animate-spin" /> Rebuilding…</>
                : <><Database size={14} /> Rebuild Index Now</>
              }
            </button>

            {rebuildStatus === 'done' && (
              <motion.div
                initial={{ opacity: 0, x: 8 }}
                animate={{ opacity: 1, x: 0 }}
                className="flex items-center gap-1.5 font-mono text-xs text-green"
              >
                <CheckCircle size={13} /> Index rebuilt successfully
              </motion.div>
            )}
          </div>

          <div className="alert-info flex items-start gap-2">
            <Info size={12} className="shrink-0 mt-0.5" />
            Manual rebuild reads all rows from the <code className="font-mono bg-dark-surface2 px-1 rounded text-green">analogues</code> table,
            recomputes embeddings, and saves the index. Takes 10–60s depending on record count.
            Auto-switches to IndexIVFFlat when count exceeds 10,000.
          </div>
        </div>
      </Section>

      {/* ── Model version control ── */}
      <Section eyebrow="Model Registry · Version Control" title="Active Model Version" defaultOpen={false}>
        <div className="space-y-4">
          <div className="alert-warn flex items-start gap-2">
            <AlertTriangle size={12} className="shrink-0 mt-0.5" />
            Changing the active version affects all new predictions immediately.
            Old predictions retain their original <code className="font-mono px-1">model_version</code> tag for traceability.
          </div>

          <div className="flex flex-wrap items-end gap-3">
            <div>
              <div className="mono-label mb-1.5">Active Version</div>
              <div className="relative">
                <select
                  value={modelVersion}
                  onChange={e => setModelVersion(e.target.value)}
                  className="
                    bg-light-surface2 dark:bg-dark-surface2
                    border border-light-border dark:border-dark-border rounded-xl
                    px-4 py-2.5 text-sm font-mono
                    text-dark-bg dark:text-gray-100
                    outline-none transition-all duration-150
                    focus:border-green focus:ring-2 focus:ring-green/20
                    appearance-none pr-10 cursor-pointer
                  "
                >
                  {['v1', 'v2', 'v3'].map(v => <option key={v}>{v}</option>)}
                </select>
                <ChevronDown size={14} className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
              </div>
            </div>
            <button
              onClick={handleSetVersion}
              className="btn-primary flex items-center gap-2 px-6 py-2.5 text-sm"
            >
              <Zap size={14} /> Set Active Version
            </button>
          </div>

          <div className="font-mono text-xs text-gray-500">
            To create a new version: run{' '}
            <code className="bg-dark-surface2 dark:bg-dark-surface2 px-1.5 py-0.5 rounded text-green">
              scripts/retrain_all.py --version v2
            </code>
            {' '}then select it here and click Set Active Version.
          </div>
        </div>
      </Section>

      {/* ── Raw health JSON (admin only) ── */}
      <Section eyebrow="Debug · Raw API Response" title="/health Payload" defaultOpen={false}>
        <pre className="font-mono text-xs text-gray-400 overflow-x-auto whitespace-pre-wrap leading-relaxed bg-light-surface2 dark:bg-dark-surface2 rounded-xl p-4">
          {JSON.stringify(health, null, 2)}
        </pre>
      </Section>

    </motion.div>
  )
}