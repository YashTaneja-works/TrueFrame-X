// Shell.jsx — navigation rail (bottom tab bar on phones), top bar and connection status.

import { FlaskConical, Gauge, MessageSquareWarning, Moon, RefreshCw, ScanSearch, Settings, Sun, SunMoon, Table2 } from 'lucide-react'
import { RANGES } from '../lib/format'
import { ago } from '../lib/format'
import { usePrefs } from '../prefs'
import { Segmented } from './ui'

export function Logo({ size = 30 }) {
  return (
    <span className="brand" style={{ padding: 0 }}>
      <svg className="brand-mark" width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
        <rect width="32" height="32" rx="8" fill="var(--accent)" />
        <path d="M8 13V9h4M24 13V9h-4M8 19v4h4M24 19v4h-4" stroke="var(--accent-ink)" strokeWidth="2.2" fill="none" strokeLinecap="round" />
        <rect x="13" y="12" width="6" height="8" rx="1.5" fill="var(--accent-ink)" />
      </svg>
      <span>
        <span className="brand-name" style={{ display: 'block' }}>TrueFrame-X</span>
        <span className="brand-sub">Detection dashboard</span>
      </span>
    </span>
  )
}

export const PAGES = [
  { id: 'overview', title: 'Overview', icon: Gauge, range: true },
  { id: 'detections', title: 'Detections', icon: Table2 },
  { id: 'check', title: 'Check media', icon: ScanSearch },
  { id: 'feedback', title: 'Feedback', icon: MessageSquareWarning },
  { id: 'model', title: 'Model', icon: FlaskConical },
  { id: 'settings', title: 'Settings', icon: Settings },
]

const THEME_NEXT = { system: 'light', light: 'dark', dark: 'system' }
const THEME_ICON = { system: SunMoon, light: Sun, dark: Moon }
const THEME_NAME = { system: 'Match system', light: 'Light', dark: 'Dark' }

export function Rail({ page }) {
  return (
    <nav className="rail" aria-label="Main">
      <div className="brand"><Logo /></div>
      <div className="nav">
        {PAGES.map(p => (
          <a key={p.id} href={`#/${p.id}`} aria-current={page === p.id ? 'page' : undefined}>
            <p.icon size={20} aria-hidden="true" />
            <span>{p.title}</span>
          </a>
        ))}
      </div>
      <div className="rail-foot kbd-hint">
        <span><kbd>r</kbd> refreshes the data</span>
        <span>All shortcuts are in Settings</span>
      </div>
    </nav>
  )
}

export function TopBar({ page, health }) {
  const prefs = usePrefs()
  const current = PAGES.find(p => p.id === page)
  const ThemeIcon = THEME_ICON[prefs.theme]
  const state = health == null ? 'unknown' : health.online ? 'online' : 'offline'
  const label = health == null
    ? 'Checking server…'
    : health.online
      ? `Online · ${health.device === 'cuda' ? 'GPU' : 'CPU'}${health.model_loaded ? '' : ' · model not loaded'}`
      : 'Server unreachable'

  return (
    <header className="topbar">
      <h1 id="page-title" tabIndex={-1}>{current?.title}</h1>
      <div className="topbar-tools">
        {current?.range && (
          <Segmented label="Time range" value={prefs.hours} onChange={hours => prefs.update({ hours })}
            options={RANGES.map(r => ({ value: r.hours, label: r.label }))} />
        )}
        <span className="pill" data-state={state} role="status">
          <span className="dot" aria-hidden="true" />
          {label}
        </span>
        <span className="muted hide-sm" aria-live="off" style={{ minWidth: 92 }}>
          {prefs.status.updatedAt ? `Updated ${ago(prefs.status.updatedAt.toISOString())}` : ''}
        </span>
        <button className="btn btn-icon" onClick={prefs.refresh} aria-label="Refresh data" title="Refresh (r)">
          <RefreshCw size={18} aria-hidden="true" className={prefs.status.refreshing ? 'spin' : ''} />
        </button>
        <button className="btn btn-icon" onClick={() => prefs.update({ theme: THEME_NEXT[prefs.theme] })}
          aria-label={`Theme: ${THEME_NAME[prefs.theme]}. Switch to ${THEME_NAME[THEME_NEXT[prefs.theme]]}`} title={`Theme: ${THEME_NAME[prefs.theme]}`}>
          <ThemeIcon size={18} aria-hidden="true" />
        </button>
      </div>
    </header>
  )
}

