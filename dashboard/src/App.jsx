// App.jsx — connection gate, hash routing, keyboard shortcuts and server health.

import { Suspense, lazy, useCallback, useEffect, useState } from 'react'
import { clearConnection, getConnection, getHealth } from './services/api'
import { PrefsProvider, usePrefs } from './prefs'
import { ToastProvider } from './components/ui'
import { Rail, TopBar } from './components/Shell'
import Connect from './components/Connect'
import Overview from './pages/Overview'
import Detections from './pages/Detections'
import { PanelSkeleton } from './components/ui'

// Heavier or rarely-opened screens load on demand.
const CheckMedia = lazy(() => import('./pages/CheckMedia'))
const Feedback = lazy(() => import('./pages/Feedback'))
const Model = lazy(() => import('./pages/Model'))
const Settings = lazy(() => import('./pages/Settings'))

const ROUTES = { overview: Overview, detections: Detections, check: CheckMedia, feedback: Feedback, model: Model, settings: Settings }
const GO_KEYS = { o: 'overview', d: 'detections', c: 'check', f: 'feedback', m: 'model', s: 'settings' }

const pageFromHash = () => {
  const id = window.location.hash.replace(/^#\//, '').split(/[/?]/)[0]
  return ROUTES[id] ? id : 'overview'
}

function Dashboard({ onDisconnect }) {
  const prefs = usePrefs()
  const [page, setPage] = useState(pageFromHash)
  const [health, setHealth] = useState(null)

  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash())
      prefs.setStatus({ updatedAt: null, refreshing: false })
      document.getElementById('page-title')?.focus({ preventScroll: true })
    }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const checkHealth = useCallback(async () => {
    try {
      setHealth({ online: true, ...(await getHealth()) })
    } catch {
      setHealth({ online: false })
    }
  }, [])

  useEffect(() => {
    checkHealth()
    const t = setInterval(() => { if (!document.hidden) checkHealth() }, 15000)
    return () => clearInterval(t)
  }, [checkHealth, prefs.tick])

  // g + letter jumps between screens; r refreshes. Ignored while typing.
  useEffect(() => {
    let armed = 0
    const onKey = e => {
      if (e.metaKey || e.ctrlKey || e.altKey) return
      if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || e.target.isContentEditable) return
      if (e.key === 'g') { armed = Date.now(); return }
      if (armed && Date.now() - armed < 1200 && GO_KEYS[e.key]) { armed = 0; window.location.hash = `#/${GO_KEYS[e.key]}`; return }
      if (e.key === 'r') prefs.refresh()
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [prefs])

  const Page = ROUTES[page]
  return (
    <div className="shell">
      <a className="skip-link" href="#main">Skip to content</a>
      <Rail page={page} />
      <div className="main">
        <TopBar page={page} health={health} />
        <main className="content" id="main">
          <Suspense fallback={<PanelSkeleton h={320} />}>
            <Page health={health} onDisconnect={onDisconnect} />
          </Suspense>
        </main>
      </div>
    </div>
  )
}

export default function App() {
  const [connected, setConnected] = useState(() => Boolean(getConnection()?.key))
  const [reason, setReason] = useState(null)

  useEffect(() => {
    const onUnauthorized = () => {
      clearConnection()
      setReason('The server no longer accepts your key. Enter the current one to continue.')
      setConnected(false)
    }
    window.addEventListener('tfx:unauthorized', onUnauthorized)
    return () => window.removeEventListener('tfx:unauthorized', onUnauthorized)
  }, [])

  const disconnect = () => { clearConnection(); setReason(null); setConnected(false) }

  return (
    <PrefsProvider>
      <ToastProvider>
        {connected
          ? <Dashboard onDisconnect={disconnect} />
          : <Connect reason={reason} onConnected={() => { setReason(null); setConnected(true) }} />}
      </ToastProvider>
    </PrefsProvider>
  )
}

