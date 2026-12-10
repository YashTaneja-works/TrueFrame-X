// Connect.jsx — first screen: where is the backend, and what is the key?
// Validates both before letting the person in, with one specific message per failure.

import { useState } from 'react'
import { Eye, EyeOff, Plug } from 'lucide-react'
import axios from 'axios'
import { defaultBackendUrl, getConnection, saveConnection } from '../services/api'
import { Note } from './ui'
import { Logo } from './Shell'

async function validate(url, key) {
  const base = url.replace(/\/+$/, '')
  try {
    await axios.get(`${base}/health`, { timeout: 8000 })
  } catch {
    return { field: 'url', message: `Can’t reach ${base || 'this address'}. Check the address and that the backend is running.` }
  }
  try {
    await axios.get(`${base}/api/v1/feedback/stats`, { timeout: 8000, headers: { 'X-API-Key': key } })
  } catch (e) {
    if (e.response?.status === 401) return { field: 'key', message: 'The server rejected that key. Copy it again from backend/.env (API_KEY).' }
    return { field: 'url', message: 'The server answered, but not like a TrueFrame-X backend. Check the address.' }
  }
  return null
}

export default function Connect({ onConnected, reason }) {
  const previous = getConnection()
  const [url, setUrl] = useState(previous?.url ?? defaultBackendUrl())
  const [key, setKey] = useState('')
  const [remember, setRemember] = useState(previous?.remember ?? true)
  const [show, setShow] = useState(false)
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState(null)

  const submit = async e => {
    e.preventDefault()
    setBusy(true)
    setProblem(null)
    const failure = await validate(url.trim(), key.trim())
    setBusy(false)
    if (failure) return setProblem(failure)
    saveConnection({ url: url.trim(), key: key.trim(), remember })
    onConnected()
  }

  return (
    <main className="connect" id="main">
      <form className="panel connect-card" onSubmit={submit} noValidate>
        <Logo size={40} />
        <div>
          <h1>Connect to your backend</h1>
          <p className="muted" style={{ marginTop: 6, fontSize: 14 }}>
            The dashboard reads detections from the TrueFrame-X server. Your key stays in this browser.
          </p>
        </div>

        {reason && <Note kind="warn">{reason}</Note>}

        <div className="field">
          <label htmlFor="url">Backend address</label>
          <input
            id="url" className="input" value={url} onChange={e => setUrl(e.target.value)} inputMode="url"
            autoComplete="url" placeholder="https://your-backend.example.com"
            aria-invalid={problem?.field === 'url'} aria-describedby="url-hint"
          />
          <span id="url-hint" className="hint">Leave empty when the dashboard is served by the backend itself.</span>
          {problem?.field === 'url' && <span role="alert" className="hint" style={{ color: 'var(--v-both)' }}>{problem.message}</span>}
        </div>

        <div className="field">
          <label htmlFor="key">API key</label>
          <div style={{ position: 'relative' }}>
            <input
              id="key" className="input" type={show ? 'text' : 'password'} value={key} onChange={e => setKey(e.target.value)}
              autoComplete="off" spellCheck="false" required aria-invalid={problem?.field === 'key'} style={{ paddingRight: 46 }}
            />
            <button type="button" className="btn btn-icon btn-quiet" onClick={() => setShow(s => !s)}
              aria-label={show ? 'Hide key' : 'Show key'} style={{ position: 'absolute', right: 0, top: 1 }}>
              {show ? <EyeOff size={18} aria-hidden="true" /> : <Eye size={18} aria-hidden="true" />}
            </button>
          </div>
          {problem?.field === 'key' && <span role="alert" className="hint" style={{ color: 'var(--v-both)' }}>{problem.message}</span>}
        </div>

        <label className="switch">
          <input type="checkbox" checked={remember} onChange={e => setRemember(e.target.checked)} />
          <span className="track" aria-hidden="true" />
          Remember me on this device
        </label>

        <button className="btn btn-primary" type="submit" disabled={busy || !key.trim()}>
          <Plug size={16} aria-hidden="true" /> {busy ? 'Connecting…' : 'Connect'}
        </button>
      </form>
    </main>
  )
}
