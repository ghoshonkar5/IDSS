import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Send, AlertCircle, Loader2, ChevronDown } from 'lucide-react'
import { analyseEnquiry } from '../api/client'

const CATEGORIES = [
  'Cat_A_Valves','Cat_B_Flanges','Cat_C_Pipework','Cat_D_Control_Systems',
  'Cat_E_Electrical','Cat_F_Instrumentation','Cat_G_Structural','Cat_H_Mechanical'
]
const REGIONS  = ['North_India','South_India','East_India','West_India','Middle_East','Southeast_Asia','Europe','Africa']
const STAGES   = ['Prospect','Qualified','Proposal','Negotiation','Closed']
const CHANNELS = ['Direct','Agent','Tender','Framework','Referral']
const TIERS    = ['High','Medium','Low']
const CURRENCIES = ['INR','USD','EUR','GBP','CNY']
const today    = new Date().toISOString().split('T')[0]

const INITIAL = {
  client_name: '', project_description: '',
  product_category: CATEGORIES[0], region: REGIONS[0],
  sales_stage: STAGES[0], channel: CHANNELS[0],
  enquiry_date: today, quote_date: today, expected_decision_date: '',
  probability_tier: 'High', win_probability_pct: 50,
  quoted_value: 1000000,
  currency_overall: 'INR', total_sales_value_overall: 1000000, fx_rate_overall: 1,
  currency_india: 'INR', total_sales_value_india: 1000000, fx_rate_india: 1,
  india_share_pct: 100,
  po_date: '', likely_award_date: '',
}

const inputCls = `
  w-full bg-light-surface2 dark:bg-dark-surface2
  border border-light-border dark:border-dark-border rounded-xl
  px-4 py-2.5 text-sm font-mono
  text-dark-bg dark:text-gray-100
  placeholder-gray-300 dark:placeholder-gray-600
  outline-none transition-all duration-150
  focus:border-green focus:ring-2 focus:ring-green/20
`

function Label({ children, required }) {
  return (
    <label className="block font-mono text-xs tracking-widest uppercase text-gray-400 dark:text-gray-500 mb-1.5">
      {children}{required && <span className="text-green ml-1">*</span>}
    </label>
  )
}

function Field({ label, required, children }) {
  return <div><Label required={required}>{label}</Label>{children}</div>
}

function Input(props) { return <input {...props} className={inputCls} /> }
function Textarea(props) { return <textarea {...props} className={inputCls + ' resize-none'} /> }

function Select({ children, ...props }) {
  return (
    <div className="relative">
      <select {...props} className={inputCls + ' appearance-none cursor-pointer pr-10'}>
        {children}
      </select>
      <ChevronDown size={14} className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
    </div>
  )
}

function SectionDivider({ eyebrow, title, subtitle }) {
  return (
    <div className="border-t border-light-border dark:border-dark-border pt-6 mt-8 mb-5">
      <div className="mono-label text-green mb-1">{eyebrow}</div>
      <div className="font-display font-bold text-base text-dark-bg dark:text-gray-50">{title}</div>
      {subtitle && <div className="font-mono text-xs text-gray-400 dark:text-gray-600 mt-0.5">{subtitle}</div>}
    </div>
  )
}

function Slider({ value, onChange }) {
  return (
    <div className="flex items-center gap-3 pt-1">
      <input
        type="range" min={0} max={100} step={1} value={value}
        onChange={onChange}
        className="flex-1 accent-green h-1.5 rounded-full cursor-pointer"
      />
      <span className="font-mono text-sm text-green w-12 text-right font-medium">{value}%</span>
    </div>
  )
}

export default function NewEnquiry() {
  const navigate = useNavigate()
  const [form, setForm] = useState(INITIAL)
  const [errors, setErrors] = useState({})
  const [loading, setLoading] = useState(false)
  const [apiError, setApiError] = useState('')

  const set = (key) => (e) => {
  let val
  if (e.target.type === 'number') {
    const parsed = parseFloat(e.target.value)
    val = isNaN(parsed) ? '' : parsed
  } else if (e.target.type === 'range') {
    val = parseInt(e.target.value, 10)
  } else {
    val = e.target.value
  }
  setForm(f => ({ ...f, [key]: val }))
  if (errors[key]) setErrors(prev => { const n = { ...prev }; delete n[key]; return n })
}

  const validate = () => {
    const e = {}
    if (!form.client_name.trim()) e.client_name = 'Required'
    if (!form.project_description.trim()) e.project_description = 'Required'
    if (form.quoted_value <= 0) e.quoted_value = 'Must be > 0'
    return e
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setApiError('')
    const errs = validate()
    if (Object.keys(errs).length) { setErrors(errs); return }
    setLoading(true)
    try {
      const payload = { ...form }
      if (!payload.expected_decision_date) delete payload.expected_decision_date
      if (!payload.po_date) delete payload.po_date
      if (!payload.likely_award_date) delete payload.likely_award_date
      const res = await analyseEnquiry(payload)
      sessionStorage.setItem('idss-last-result', JSON.stringify(res.data))
      navigate('/results')
    } catch (err) {
      setApiError(err.response?.data?.detail || err.message || 'Could not reach API — is the backend running on port 8000?')
    } finally {
      setLoading(false)
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
    >
      {/* Page header */}
      <div className="page-header">
        <div className="page-eyebrow">○ New Enquiry</div>
        <h1 className="page-title">Submit Project for Analysis</h1>
        <p className="page-sub">AI-powered cost, margin and risk estimation in under 6 seconds.</p>
      </div>

      <form onSubmit={handleSubmit} noValidate>
        <div className="card p-5 sm:p-7">

          {/* ── Section 01: Project Details ── */}
          <div className="mono-label text-green mb-5">01 · Project Details</div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="Client Name" required>
              <Input
                type="text"
                placeholder="e.g. Reliance Industries Ltd"
                value={form.client_name}
                onChange={set('client_name')}
              />
              {errors.client_name && <p className="font-mono text-xs text-red-400 mt-1">{errors.client_name}</p>}
            </Field>

            <Field label="Product Category" required>
              <Select value={form.product_category} onChange={set('product_category')}>
                {CATEGORIES.map(c => <option key={c}>{c}</option>)}
              </Select>
            </Field>

            <Field label="Region" required>
              <Select value={form.region} onChange={set('region')}>
                {REGIONS.map(r => <option key={r}>{r}</option>)}
              </Select>
            </Field>

            <Field label="Sales Stage" required>
              <Select value={form.sales_stage} onChange={set('sales_stage')}>
                {STAGES.map(s => <option key={s}>{s}</option>)}
              </Select>
            </Field>

            <Field label="Channel">
              <Select value={form.channel} onChange={set('channel')}>
                {CHANNELS.map(c => <option key={c}>{c}</option>)}
              </Select>
            </Field>

            <Field label="Probability Tier" required>
              <Select value={form.probability_tier} onChange={set('probability_tier')}>
                {TIERS.map(t => <option key={t}>{t}</option>)}
              </Select>
            </Field>

            <Field label="Enquiry Date" required>
              <Input type="date" value={form.enquiry_date} onChange={set('enquiry_date')} />
            </Field>

            <Field label="Quote Date" required>
              <Input type="date" value={form.quote_date} onChange={set('quote_date')} />
            </Field>

            <Field label="Expected Decision Date">
              <Input type="date" value={form.expected_decision_date} onChange={set('expected_decision_date')} />
            </Field>

            <Field label="Win Probability %">
              <Slider value={form.win_probability_pct} onChange={set('win_probability_pct')} />
            </Field>
          </div>

          {/* Project description — full width */}
          <div className="mt-4">
            <Field label="Project Description" required>
              <Textarea
                rows={5}
                placeholder="Describe the project scope, materials, quantities, standards (ISO/ASME/BIS), deadlines, complexity..."
                value={form.project_description}
                onChange={set('project_description')}
              />
              {errors.project_description && <p className="font-mono text-xs text-red-400 mt-1">{errors.project_description}</p>}
              <div className="font-mono text-xs text-gray-500 dark:text-gray-700 mt-1 text-right">
                {form.project_description.length} chars
              </div>
            </Field>
          </div>

          {/* ── Section 02: Financial Details ── */}
          <SectionDivider
            eyebrow="02 · Financial Details"
            title="Multi-Currency Values"
            subtitle="FX rates at time of enquiry — models normalise to INR internally"
          />

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="Quoted Value" required>
              <Input type="number" min={0} step={50000} value={form.quoted_value} onChange={set('quoted_value')} />
              {errors.quoted_value && <p className="font-mono text-xs text-red-400 mt-1">{errors.quoted_value}</p>}
            </Field>

            <Field label="Currency (Overall)">
              <Select value={form.currency_overall} onChange={set('currency_overall')}>
                {CURRENCIES.map(c => <option key={c}>{c}</option>)}
              </Select>
            </Field>

            <Field label="Total Sales Value (Overall)">
              <Input type="number" min={0} step={50000} value={form.total_sales_value_overall} onChange={set('total_sales_value_overall')} />
            </Field>

            <Field label="FX Rate (Overall → INR)">
              <Input type="number" min={0.01} step={0.01} value={form.fx_rate_overall} onChange={set('fx_rate_overall')} />
            </Field>

            <Field label="Currency (India)">
              <Select value={form.currency_india} onChange={set('currency_india')}>
                {CURRENCIES.map(c => <option key={c}>{c}</option>)}
              </Select>
            </Field>

            <Field label="Total Sales Value (India)">
              <Input type="number" min={0} step={50000} value={form.total_sales_value_india} onChange={set('total_sales_value_india')} />
            </Field>

            <Field label="FX Rate (India → INR)">
              <Input type="number" min={0.01} step={0.01} value={form.fx_rate_india} onChange={set('fx_rate_india')} />
            </Field>

            <Field label="India Share %">
              <Slider value={form.india_share_pct} onChange={set('india_share_pct')} />
            </Field>
          </div>

          {/* ── Section 03: Award Date ── */}
          <SectionDivider
            eyebrow="03 · Award Date"
            title="PO or Likely Award"
            subtitle="PO date takes precedence — used by the cash flow model"
          />

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="PO Date (if confirmed)">
              <Input type="date" value={form.po_date} onChange={set('po_date')} />
            </Field>
            <Field label="Likely Award Date">
              <Input type="date" value={form.likely_award_date} onChange={set('likely_award_date')} />
            </Field>
          </div>

          {/* API error */}
          {apiError && (
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="mt-6 flex items-start gap-3 bg-red-500/5 border border-red-500/20 border-l-4 border-l-red-500 rounded-xl p-4"
            >
              <AlertCircle size={16} className="text-red-400 flex-shrink-0 mt-0.5" />
              <span className="font-mono text-xs text-red-400">{apiError}</span>
            </motion.div>
          )}

          {/* Submit */}
          <div className="mt-8 flex flex-col sm:flex-row items-center gap-4">
            <button
              type="submit"
              disabled={loading}
              className="btn-primary w-full sm:w-auto flex items-center justify-center gap-2 px-8 py-3 text-base disabled:opacity-60 disabled:cursor-not-allowed"
            >
              {loading
                ? <><Loader2 size={16} className="animate-spin" />Analysing...</>
                : <><Send size={16} />Analyse Project</>
              }
            </button>
            {loading && (
              <motion.p
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="font-mono text-xs text-gray-400 dark:text-gray-600"
              >
                Running 7-step AI pipeline — typically under 6 seconds...
              </motion.p>
            )}
          </div>

        </div>
      </form>
    </motion.div>
  )
}