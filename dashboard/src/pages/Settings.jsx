// Settings.jsx — viewer preferences and the connection. Changes apply immediately, no Save button.

import { useState } from 'react'
import { Copy, LogOut } from 'lucide-react'
import { getConnection } from '../services/api'
import { usePrefs } from '../prefs'
import { Note, Panel, Segmented, useToast } from '../components/ui'

const SHORTCUTS = [
  ['g then o', 'Overview'], ['g then d', 'Detections'], ['g then c', 'Check media'], ['g then f', 'Feedback'],
  ['g then m', 'Model'], ['g then s', 'Settings'], ['r', 'Refresh data'], ['/', 'Search detections'],
]

export default function Settings({ health, onDisconnect }) {
  const prefs = usePrefs()
  const toast = useToast()
  const conn = getConnection()
  const [confirm, setConfirm] = useState(false)
  const url = conn?.url || window.location.origin

  const copy = async text => {
    try {
      await navigator.clipboard.writeText(text)
      toast('Copied')
    } catch {
      toast('Couldn’t copy. Select the text and copy it by hand.')
    }
  }

  return (
    <>
      <div className="grid grid-2" style={{ alignItems: 'start' }}>
        <Panel title="Display">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
            <div className="field">
              <span className="label">Theme</span>
              <Segmented label="Theme" value={prefs.theme} onChange={theme => prefs.update({ theme })}
                options={[{ value: 'system', label: 'Match system' }, { value: 'light', label: 'Light' }, { value: 'dark', label: 'Dark' }]} />
            </div>
            <div className="field">
              <span className="label">Refresh data</span>
              <Segmented label="Refresh interval" value={prefs.refreshSeconds} onChange={refreshSeconds => prefs.update({ refreshSeconds })}
                options={[{ value: 10, label: 'Every 10 s' }, { value: 30, label: 'Every 30 s' }, { value: 60, label: 'Every minute' }, { value: 0, label: 'Manual' }]} />
              <span className="hint">Updates pause while this tab is in the background.</span>
            </div>
          </div>
        </Panel>

        <Panel title="Connection">
          <dl className="dl" style={{ marginBottom: 16 }}>
            <dt>Backend</dt>
            <dd style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
              <span>{url}</span>
              <button className="btn btn-icon btn-quiet" onClick={() => copy(url)} aria-label="Copy backend address"><Copy size={16} aria-hidden="true" /></button>
            </dd>
            <dt>Status</dt>
            <dd>{health == null ? 'Checking…' : health.online ? 'Online' : 'Unreachable'}</dd>
            <dt>API key</dt>
            <dd>Stored in this browser ({conn?.remember ? 'until you disconnect' : 'for this session only'})</dd>
          </dl>
          {!confirm ? (
            <button className="btn" onClick={() => setConfirm(true)}><LogOut size={16} aria-hidden="true" /> Disconnect</button>
          ) : (
            <Note kind="warn">
              You’ll need the address and key again to reconnect.
              <div style={{ display: 'flex', gap: 8, marginTop: 10 }}>
                <button className="btn btn-danger" onClick={onDisconnect}>Disconnect</button>
                <button className="btn" onClick={() => setConfirm(false)}>Keep me connected</button>
              </div>
            </Note>
          )}
        </Panel>
      </div>

      <Panel title="Keyboard shortcuts">
        <dl className="dl" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))' }}>
          {SHORTCUTS.map(([keys, what]) => (
            <div key={keys} style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
              <dt style={{ minWidth: 84 }}>{keys.split(' then ').map((k, i) => (<span key={k}>{i > 0 && ' then '}<kbd>{k}</kbd></span>))}</dt>
              <dd>{what}</dd>
            </div>
          ))}
        </dl>
      </Panel>
    </>
  )
}
