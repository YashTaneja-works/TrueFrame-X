// prefs.jsx — viewer preferences (theme, time range, refresh rate) and the shared refresh signal.

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'

const KEY = 'tfx.prefs'
const DEFAULTS = { theme: 'system', hours: 168, refreshSeconds: 30 }

function load() {
  try {
    return { ...DEFAULTS, ...JSON.parse(localStorage.getItem(KEY) || '{}') }
  } catch {
    return DEFAULTS
  }
}

const PrefsCtx = createContext(null)
export const usePrefs = () => useContext(PrefsCtx)

export function PrefsProvider({ children }) {
  const [prefs, setPrefs] = useState(load)
  const [tick, setTick] = useState(0)
  const [status, setStatus] = useState({ updatedAt: null, refreshing: false })

  const update = useCallback(patch => setPrefs(p => ({ ...p, ...patch })), [])
  const refresh = useCallback(() => setTick(t => t + 1), [])

  useEffect(() => {
    try { localStorage.setItem(KEY, JSON.stringify(prefs)) } catch { /* ignore */ }
  }, [prefs])

  // "system" follows the OS setting live; an explicit choice wins.
  useEffect(() => {
    const mq = window.matchMedia('(prefers-color-scheme: dark)')
    const apply = () => {
      const dark = prefs.theme === 'dark' || (prefs.theme === 'system' && mq.matches)
      document.documentElement.dataset.theme = dark ? 'dark' : 'light'
    }
    apply()
    mq.addEventListener('change', apply)
    return () => mq.removeEventListener('change', apply)
  }, [prefs.theme])

  const value = useMemo(() => ({ ...prefs, update, tick, refresh, status, setStatus }), [prefs, update, tick, refresh, status])
  return <PrefsCtx.Provider value={value}>{children}</PrefsCtx.Provider>
}
