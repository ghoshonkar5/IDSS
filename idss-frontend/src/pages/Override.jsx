import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  AlertCircle, CheckCircle, ChevronDown, FileText,
  Loader2, Lock, Shield, Info
} from 'lucide-react'
import { postOverride } from '../api/client'
import { useRole } from '../context/RoleContext'

// ─── constants ────────────────────────────────────────────────────────────────
const MIN_REASON_LEN = 20

// Every overrideable field: key sent to API, display label, type, unit hint
const OVERRIDE_FIELDS = [
  // M1 Cost
  { key: 'm1_cost_inr_p10',        label: 'Cost P10 (Optimistic)',    section: 'M1 · Cost',    type: 'number', unit: '₹ INR',   hint: 'Lower-bound cost estimate' },
  { key: 'm1_cost_inr_p50',        label: 'Cost P50 (Most Likely)',   section: 'M1 · Cost',    type: 'number', unit: '₹ INR',   hint: 'Central cost estimate used in margin calc' },
  { key: 'm1_cost_inr_p90',        label: 'Cost P90 (Pessimistic)',   section: 'M1 · Cost',    type: 'number', unit: '₹ INR',   hint: 'Upper-bound cost estimate' },
  { key: 'm1_cost_materials_inr',  label: 'Materials Cost',           section: 'M1 · Cost',    type: 'number', unit: '₹ INR',   hint: 'Raw materials component' },
  { key: 'm1_cost_labour_inr',     label: 'Labour Cost',              section: 'M1 · Cost',    type: 'number', unit: '₹ INR',   hint: 'Labour and installation component' },
  { key: 'm1_cost_logistics_inr',  label: 'Logistics Cost',           section: 'M1 · Cost',    type: 'number', unit: '₹ INR',   hint: 'Transport, freight, customs' },
  { key: 'm1_cost_overhead_inr',   label: 'Overhead Cost',            section: 'M1 · Cost',    type: 'number', unit: '₹ INR',   hint: 'Indirect costs, PMC, contingency' },
  // M3 Margin
  { key: 'm3_margin_p10',          label: 'Margin P10 (Optimistic)',  section: 'M3 · Margin',  type: 'number', unit: '%',        hint: 'Best-case margin %' },
  { key: 'm3_margin_p50',          label: 'Margin P50 (Most Likely)', section: 'M3 · Margin',  type: 'number', unit: '%',        hint: 'Central margin used in reporting' },
  { key: 'm3_margin_p90',          label: 'Margin P90 (Pessimistic)', section: 'M3 · Margin',  type: 'number', unit: '%',        hint: 'Worst-case margin %' },
  { key: 'm3_margin_india_p50',    label: 'India Margin P50',         section: 'M3 · Margin',  type: 'number', unit: '%',        hint: 'India-specific margin at P50' },
  // M4 Risk
  { key: 'm4_loss_probability',    label: 'Loss Probability',         section: 'M4 · Risk',    type: 'number', unit: '0–1',      hint: 'Decimal 0.00–1.00 (e.g. 0.35 = 35%)' },
  { key: 'm4_risk_label',          label: 'Risk Label',               section: 'M4 · Risk',    type: 'select', options: ['Low', 'Medium', 'High'], hint: 'Override the risk band shown to users' },
]

const SECTIONS = [...new Set(OVERRIDE_FIELDS.map(f => f.section))]

// ─── helpers ─────────────────────────────────────────name──────────────────────
const fmtCr = (n) => n == null ? '—' : `₹${(n / 1e7).toFixed(2)} Cr`
const pct   = (n) => n == null ? '—' : `${Number(n).toFixed(1)}%`

function displayOriginal(field, val) {
  if (val == null) return '—'
  if (field.unit === '₹ INR') return fmtCr(val)
  if (field.unit === '%')     return pct(val)
  return String(val)
}

// ─── sub-components ───────────────────────────────────────────────────────────
const inputCls = `
  w-full bg-light-surface2 dark:bg-dark-surface2
  border border-light-border dark:border-dark-border rounded-xl
  px-4 py-2.5 text-sm font-mono
  text-dark-bg dark:text-gray-100
  placeholder-gray-400 dark:placeholder-gray-600
  outline-none transition-all duration-150
  focus:border-green focus:ring-2 focus:ring-green/20
`

function FieldSelect({ field, value, onChange }) {
  return (
    <div className="relative">
      <select value={value} onChange={onChange} className={inputCls + ' appearance-none cursor-pointer pr-10'}>
        <option value="">— select —</option>
        {field.options.map(o => <option key={o}>{o}</option>)}
      </select>
      <ChevronDown size={14} className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
    </div>
  )
}

function ReasonMeter({ text }) {
  const len  = text.length
  const done = len >= MIN_REASON_LEN
  const pct  = Math.min(100, Math.round((len / MIN_REASON_LEN) * 100))
  const color = done ? '#8DC63F' : len > 10 ? '#F59E0B' : '#EF4444'

  return (
    <div className="space-y-1.5">
      <div className="h-1 rounded-full bg-light-surface2 dark:bg-dark-surface2 overflow-hidden">
        <motion.div
          animate={{ width: `${pct}%` }}
          transition={{ duration: 0.2 }}
          className="h-full rounded-full"
          style={{ background: color }}
        />
      </div>
      <div className="flex justify-between font-mono text-xs">
        <span style={{ color: done ? '#8DC63F' : '#6B7280' }}>
          {done ? '✓ Reason accepted' : `${MIN_REASON_LEN - len} more characters required`}
        </span>
        <span className="text-gray-500">{len} / {MIN_REASON_LEN}</span>
      </div>
    </div>
  )
}

// ─── main page ────────────────────────────────────────────────────────────────
export default function Override() {
  const navigate  = useNavigate()
  const { role, can } = useRole()

  // Pull last result from session
  const [result, setResult]       = useState(null)
  const [enquiryId, setEnquiryId] = useState('')

  const [selectedField, setSelectedField] = useState('')
  const [overrideValue, setOverrideValue] = useState('')
  const [reasonText, setReasonText]       = useState('')
  const [loading, setLoading]             = useState(false)
  const [success, setSuccess]             = useState(false)
  const [apiError, setApiError]           = useState('')
  const [fieldError, setFieldError]       = useState('')

  useEffect(() => {
    const raw = sessionStorage.getItem('idss-last-result')
    if (raw) {
      try {
        const parsed = JSON.parse(raw)
        setResult(parsed)
        setEnquiryId(parsed.enquiry_id || parsed.enquiry_id || '')
      } catch { /* ignore */ }
    }
  }, [])

  // Guard — only engineering and admin can override
  if (!can('override')) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] gap-4">
        <div className="card p-8 text-center max-w-sm">
          <Lock size={32} className="text-gray-500 mx-auto mb-3" />
          <p className="font-display font-bold text-dark-bg dark:text-gray-100 mb-1">Access Restricted</p>
          <p className="font-mono text-xs text-gray-500">
            Only <span className="text-green">Engineering</span> and <span className="text-green">Admin</span> roles can submit overrides.
          </p>
        </div>
      </div>
    )
  }

  const activeField = OVERRIDE_FIELDS.find(f => f.key === selectedField)

  // Get original value from stored result for comparison
  const getOriginal = (key) => {
    if (!result) return null
    // Handle both flat and nested (m1/m2/m3/m4)
    return result[key]
      ?? result.m1?.[key] ?? result.m2?.[key]
      ?? result.m3?.[key] ?? result.m4?.[key]
      ?? null
  }

  const validateValue = () => {
    if (!overrideValue.trim()) { setFieldError('Enter a value'); return false }
    if (activeField?.type === 'number') {
      const n = parseFloat(overrideValue)
      if (isNaN(n)) { setFieldError('Must be a number'); return false }
      if (activeField.key === 'm4_loss_probability' && (n < 0 || n > 1)) {
        setFieldError('Must be between 0 and 1'); return false
      }
      if (activeField.unit === '%' && (n < -100 || n > 100)) {
        setFieldError('Percentage must be between -100 and 100'); return false
      }
    }
    setFieldError('')
    return true
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setApiError('')
    if (!selectedField)                   { setFieldError('Select a field'); return }
    if (!validateValue())                 return
    if (reasonText.length < MIN_REASON_LEN) return   // button disabled, but guard anyway

    setLoading(true)
    try {
      const payload = {
        enquiry_id:     enquiryId || 'UNKNOWN',
        field_name:     selectedField,
        original_value: String(getOriginal(selectedField) ?? ''),
        override_value: overrideValue.trim(),
        reason_text:    reasonText.trim(),
        analyst_role:   role,
      }
      await postOverride(payload)
      setSuccess(true)
      setOverrideValue('')
      setReasonText('')
      setSelectedField('')
    } catch (err) {
      setApiError(
        err.response?.data?.detail
        || err.message
        || 'Could not reach API — is the backend running on port 8000?'
      )
    } finally {
      setLoading(false)
    }
  }

  const resetForm = () => {
    setSuccess(false)
    setApiError('')
    setFieldError('')
    setSelectedField('')
    setOverrideValue('')
    setReasonText('')
  }

  const canSubmit = selectedField && overrideValue.trim() && reasonText.length >= MIN_REASON_LEN && !loading

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
      className="space-y-4 max-w-2xl"
    >
      {/* ── Header ── */}
      <div className="page-header mb-4">
        <div className="page-eyebrow">○ Analyst Override</div>
        <h1 className="page-title">Override Prediction</h1>
        <p className="page-sub">Permanently logged. Requires a minimum {MIN_REASON_LEN}-character justification.</p>
      </div>

      {/* ── Context banner — which enquiry ── */}
      {enquiryId ? (
        <div className="alert-info flex items-center gap-2">
          <Shield size={12} className="shrink-0" />
          Overriding prediction for <span className="text-green font-semibold ml-1">{enquiryId}</span>
        </div>
      ) : (
        <div className="alert-warn flex items-start gap-2">
          <AlertCircle size={12} className="shrink-0 mt-0.5" />
          No enquiry loaded — submit an enquiry first, then return here to override its predictions.
          <button onClick={() => navigate('/enquiry')} className="ml-auto text-green hover:underline font-mono text-xs whitespace-nowrap">
            Go to New Enquiry →
          </button>
        </div>
      )}

      {/* ── Success state ── */}
      <AnimatePresence>
        {success && (
          <motion.div
            initial={{ opacity: 0, scale: 0.97 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.97 }}
            className="card p-6 text-center space-y-3"
          >
            <CheckCircle size={36} className="text-green mx-auto" />
            <p className="font-display font-bold text-dark-bg dark:text-gray-100">Override Recorded</p>
            <p className="font-mono text-xs text-gray-400">
              This override is permanently stored and will appear in the Audit Log.
              It feeds back into model improvement analysis.
            </p>
            <div className="flex gap-3 justify-center pt-1">
              <button onClick={resetForm} className="btn-primary px-6 py-2.5 text-sm">
                Another Override
              </button>
              <button onClick={() => navigate('/audit')} className="btn-ghost px-5 py-2.5 text-xs">
                View Audit Log
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── Form ── */}
      {!success && (
        <form onSubmit={handleSubmit} noValidate>
          <div className="card p-5 sm:p-7 space-y-6">

            {/* ── Step 1: Field selector ── */}
            <div>
              <div className="mono-label text-green mb-4">01 · Select Field to Override</div>

              <div className="space-y-3">
                {SECTIONS.map(section => (
                  <div key={section}>
                    <div className="mono-label mb-2">{section}</div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      {OVERRIDE_FIELDS.filter(f => f.section === section).map(field => {
                        const original = getOriginal(field.key)
                        const isSelected = selectedField === field.key
                        return (
                          <button
                            key={field.key}
                            type="button"
                            onClick={() => {
                              setSelectedField(field.key)
                              setOverrideValue('')
                              setFieldError('')
                            }}
                            className={`
                              text-left px-4 py-3 rounded-xl border transition-all duration-150
                              ${isSelected
                                ? 'border-green bg-green-dim'
                                : 'border-light-border dark:border-dark-border bg-light-surface2 dark:bg-dark-surface2 hover:border-green/50'
                              }
                            `}
                          >
                            <div className={`font-mono text-xs font-medium ${isSelected ? 'text-green' : 'text-dark-bg dark:text-gray-200'}`}>
                              {field.label}
                            </div>
                            <div className="font-mono text-xs text-gray-500 mt-0.5">
                              Current: <span className={isSelected ? 'text-green/80' : 'text-gray-400'}>
                                {displayOriginal(field, original)}
                              </span>
                            </div>
                          </button>
                        )
                      })}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* ── Step 2: New value ── */}
            <AnimatePresence>
              {activeField && (
                <motion.div
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: 4 }}
                  transition={{ duration: 0.25 }}
                >
                  <div className="border-t border-light-border dark:border-dark-border pt-6">
                    <div className="mono-label text-green mb-4">02 · New Value</div>

                    {/* Hint */}
                    <div className="alert-info flex items-start gap-2 mb-4">
                      <Info size={12} className="shrink-0 mt-0.5" />
                      <span>{activeField.hint} — unit: <strong>{activeField.unit}</strong></span>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 items-start">
                      {/* Original (read-only) */}
                      <div>
                        <label className="mono-label mb-1.5">Original Value</label>
                        <div className={inputCls + ' opacity-50 cursor-not-allowed bg-light-surface dark:bg-dark-surface'}>
                          {displayOriginal(activeField, getOriginal(activeField.key))}
                        </div>
                      </div>

                      {/* Override value */}
                      <div>
                        <label className="mono-label mb-1.5">
                          Override Value <span className="text-green">*</span>
                        </label>
                        {activeField.type === 'select' ? (
                          <FieldSelect
                            field={activeField}
                            value={overrideValue}
                            onChange={e => { setOverrideValue(e.target.value); setFieldError('') }}
                          />
                        ) : (
                          <input
                            type="number"
                            step="any"
                            placeholder={`Enter ${activeField.unit}`}
                            value={overrideValue}
                            onChange={e => { setOverrideValue(e.target.value); setFieldError('') }}
                            className={inputCls}
                          />
                        )}
                        {fieldError && (
                          <p className="font-mono text-xs text-red-400 mt-1">{fieldError}</p>
                        )}
                      </div>
                    </div>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* ── Step 3: Justification ── */}
            <AnimatePresence>
              {activeField && (
                <motion.div
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: 4 }}
                  transition={{ duration: 0.25, delay: 0.05 }}
                >
                  <div className="border-t border-light-border dark:border-dark-border pt-6 space-y-3">
                    <div className="mono-label text-green mb-1">03 · Justification</div>
                    <p className="font-mono text-xs text-gray-500">
                      Permanent record — cannot be deleted. Used for model improvement analysis.
                    </p>
                    <textarea
                      rows={4}
                      placeholder="e.g. Adjusted P50 cost based on vendor quote received 12 May 2026 — supplier confirmed ₹2.1Cr for materials, 18% below model estimate due to bulk discount..."
                      value={reasonText}
                      onChange={e => setReasonText(e.target.value)}
                      className={inputCls + ' resize-none'}
                    />
                    <ReasonMeter text={reasonText} />
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* ── API error ── */}
            {apiError && (
              <motion.div
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                className="alert-error flex items-start gap-2"
              >
                <AlertCircle size={12} className="shrink-0 mt-0.5" />
                {apiError}
              </motion.div>
            )}

            {/* ── Submit ── */}
            {activeField && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="flex flex-col sm:flex-row items-start sm:items-center gap-4 pt-2"
              >
                <button
                  type="submit"
                  disabled={!canSubmit}
                  className="btn-primary flex items-center gap-2 px-8 py-3 text-base disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  {loading
                    ? <><Loader2 size={16} className="animate-spin" /> Saving…</>
                    : <><FileText size={16} /> Submit Override</>
                  }
                </button>
                <p className="font-mono text-xs text-gray-500">
                  {!canSubmit && reasonText.length < MIN_REASON_LEN
                    ? `Add ${MIN_REASON_LEN - reasonText.length} more characters to the justification`
                    : 'Override will be permanently logged with your role and timestamp'
                  }
                </p>
              </motion.div>
            )}

          </div>
        </form>
      )}

    </motion.div>
  )
}