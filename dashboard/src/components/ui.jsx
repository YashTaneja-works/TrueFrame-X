// ui.jsx — small shared building blocks. Keeping them together keeps wording and behaviour consistent.

import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import {
  AlertTriangle, ArrowDownRight, ArrowUpRight, Bot, CheckCircle2, CircleHelp, EyeOff, Inbox,
  ScanFace, ShieldAlert, X, RefreshCw,
} from 'lucide-react'
import { VERDICTS, verdictOf } from '../lib/format'

export const VERDICT_ICON = {
  authentic: CheckCircle2,
  ai: Bot,
  face: ScanFace,
  both: ShieldAlert,
  flagged: ShieldAlert,
  uncertain: CircleHelp,
  noface: EyeOff,
}

/** Verdict as colour + icon + words, so it never relies on colour alone. */
export function Verdict({ of, record }) {
  const key = of ?? verdictOf(record)
  const Icon = VERDICT_ICON[key]
  return (
    <span className="verdict" data-v={key}>
      <Icon size={15} aria-hidden="true" />
      {VERDICTS[key].label}
    </span>
  )
}

export function Panel({ title, hint, actions, children, className = '', as: Tag = 'section', ...rest }) {
  return (
    <Tag className={`panel ${className}`} {...rest}>
      {(title || actions) && (
        <div className="panel-head">
          <div>
            {title && <h2>{title}</h2>}
            {hint && <p>{hint}</p>}
          </div>
          {actions}
        </div>
      )}
      {children}
    </Tag>
  )
}

/** Compare against the previous window. `goodWhen` says which direction is the happy one. */
export function Kpi({ label, value, unit, delta, deltaFormat, goodWhen = 'down', footnote }) {
  let deltaNode = null
  if (delta != null && Number.isFinite(delta) && delta !== 0) {
    const up = delta > 0
    const good = goodWhen === 'neutral' ? null : (goodWhen === 'down') === !up
    const Arrow = up ? ArrowUpRight : ArrowDownRight
    deltaNode = (
      <span className={`kpi-delta ${good == null ? '' : good ? 'down' : 'up'}`}>
        <Arrow size={14} aria-hidden="true" />
        {deltaFormat(Math.abs(delta))} {up ? 'higher' : 'lower'} than the period before
      </span>
    )
  }
  return (
    <div className="panel kpi">
      <span className="kpi-label">{label}</span>
      <span className="kpi-value">
        {value}
        {unit && <small>{unit}</small>}
      </span>
      {deltaNode ?? (footnote && <span className="kpi-delta">{footnote}</span>)}
    </div>
  )
}

export function Segmented({ label, options, value, onChange }) {
  return (
    <div className="seg" role="group" aria-label={label}>
      {options.map(o => (
        <button key={o.value} type="button" aria-pressed={value === o.value} onClick={() => onChange(o.value)}>
          {o.label}
        </button>
      ))}
    </div>
  )
}

export function Switch({ checked, onChange, children }) {
  return (
    <label className="switch">
      <input type="checkbox" checked={checked} onChange={e => onChange(e.target.checked)} />
      <span className="track" aria-hidden="true" />
      {children}
    </label>
  )
}

export function Note({ kind = 'info', children, onRetry }) {
  const Icon = kind === 'info' ? CircleHelp : AlertTriangle
  return (
    <div className="note" data-kind={kind} role={kind === 'error' ? 'alert' : 'status'}>
      <Icon size={18} aria-hidden="true" />
      <div>{children}</div>
      {onRetry && (
        <button className="btn" type="button" onClick={onRetry}>
          <RefreshCw size={14} aria-hidden="true" /> Try again
        </button>
      )}
    </div>
  )
}

export function Empty({ icon: Icon = Inbox, title, children, action }) {
  return (
    <div className="empty">
      <Icon size={32} aria-hidden="true" />
      <h3>{title}</h3>
      {children && <p>{children}</p>}
      {action}
    </div>
  )
}

export function Skeleton({ h = 20, w = '100%', style }) {
  return <div className="skeleton" style={{ height: h, width: w, ...style }} aria-hidden="true" />
}

export function PanelSkeleton({ h = 220 }) {
  return (
    <div className="panel" aria-busy="true" aria-label="Loading">
      <Skeleton h={18} w="40%" style={{ marginBottom: 16 }} />
      <Skeleton h={h} />
    </div>
  )
}

/** Horizontal confidence meter with the number beside it. */
export function Meter({ value, colour }) {
  return (
    <span className="meter">
      <span className="meter-bar" aria-hidden="true">
        <i style={{ width: `${Math.round((value ?? 0) * 100)}%`, background: colour }} />
      </span>
      <span>{value == null ? '—' : `${(value * 100).toFixed(0)}%`}</span>
    </span>
  )
}

/** Slide-over detail panel: traps focus, closes on Escape, returns focus to the opener. */
export function Drawer({ title, onClose, children }) {
  const ref = useRef(null)
  useEffect(() => {
    const opener = document.activeElement
    ref.current?.focus()
    const onKey = e => {
      if (e.key === 'Escape') onClose()
      if (e.key === 'Tab') {
        const items = ref.current.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')
        if (!items.length) return
        const first = items[0]
        const last = items[items.length - 1]
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus() }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus() }
      }
    }
    document.addEventListener('keydown', onKey)
    return () => { document.removeEventListener('keydown', onKey); opener?.focus?.() }
  }, [onClose])

  return (
    <>
      <div className="scrim" onClick={onClose} aria-hidden="true" />
      <aside className="drawer" role="dialog" aria-modal="true" aria-label={title} ref={ref} tabIndex={-1}>
        <div className="drawer-head">
          <h2>{title}</h2>
          <button className="btn btn-icon btn-quiet" onClick={onClose} aria-label="Close details">
            <X size={20} aria-hidden="true" />
          </button>
        </div>
        {children}
      </aside>
    </>
  )
}

const ToastCtx = createContext(() => {})
export const useToast = () => useContext(ToastCtx)

export function ToastProvider({ children }) {
  const [items, setItems] = useState([])
  const push = useCallback(message => {
    const id = Math.random()
    setItems(list => [...list, { id, message }])
    setTimeout(() => setItems(list => list.filter(t => t.id !== id)), 3500)
  }, [])
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="toast-host" role="status" aria-live="polite">
        {items.map(t => <div key={t.id} className="toast">{t.message}</div>)}
      </div>
    </ToastCtx.Provider>
  )
}
