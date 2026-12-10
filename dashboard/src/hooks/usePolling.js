// usePolling.js — load data now, then keep it fresh while the tab is visible.
import { useCallback, useEffect, useRef, useState } from 'react'
import { explainError } from '../services/api'
import { usePrefs } from '../prefs'

/**
 * @param loader   async () => data
 * @param deps     reload (and clear) when these change
 * @param report   publish "updated at" to the top bar (one poller per page should do this)
 * Refresh rate and the manual refresh button come from the viewer's preferences.
 * Previous data stays on screen during refreshes and failures so the UI never blanks out.
 */
export default function usePolling(loader, deps = [], { report = false, every } = {}) {
  const prefs = usePrefs()
  const seconds = every ?? prefs.refreshSeconds
  const [state, setState] = useState({ data: null, error: null, loading: true, refreshing: false, updatedAt: null })
  const loaderRef = useRef(loader)
  loaderRef.current = loader
  const alive = useRef(true)

  const load = useCallback(async (initial = false) => {
    setState(s => ({ ...s, loading: initial, refreshing: !initial }))
    if (report) prefs.setStatus(s => ({ ...s, refreshing: true }))
    try {
      const data = await loaderRef.current()
      if (!alive.current) return
      const updatedAt = new Date()
      setState({ data, error: null, loading: false, refreshing: false, updatedAt })
      if (report) prefs.setStatus({ updatedAt, refreshing: false })
    } catch (e) {
      if (!alive.current) return
      setState(s => ({ ...s, error: explainError(e), loading: false, refreshing: false }))
      if (report) prefs.setStatus(s => ({ ...s, refreshing: false }))
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [report])

  useEffect(() => {
    alive.current = true
    setState(s => ({ ...s, data: null, error: null }))
    load(true)
    return () => { alive.current = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)

  useEffect(() => {
    if (!seconds) return undefined
    const timer = setInterval(() => { if (!document.hidden) load(false) }, seconds * 1000)
    return () => clearInterval(timer)
  }, [seconds, load])

  // top-bar refresh button
  const first = useRef(true)
  useEffect(() => {
    if (first.current) { first.current = false; return }
    load(false)
  }, [prefs.tick, load])

  return { ...state, reload: () => load(false) }
}
