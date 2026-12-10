// Feedback.jsx — where people disagreed with the detector. This is the retraining to-do list.

import { useMemo, useState } from 'react'
import { ChevronLeft, ChevronRight, MessageSquareWarning } from 'lucide-react'
import usePolling from '../hooks/usePolling'
import { getFeedback, getFeedbackStats, getRuntimeConfig } from '../services/api'
import { USER_LABEL_TEXT, ago, num, pct, stamp, verdictOf } from '../lib/format'
import { Empty, Kpi, Note, Panel, PanelSkeleton, Switch, Verdict } from '../components/ui'

const PAGE = 20

export default function Feedback() {
  const [onlyWrong, setOnlyWrong] = useState(true)
  const [page, setPage] = useState(0)
  const stats = usePolling(() => getFeedbackStats(), [], { report: true })
  const list = usePolling(() => getFeedback({ only_wrong: onlyWrong, skip: page * PAGE, limit: PAGE }), [onlyWrong, page])
  const config = usePolling(() => getRuntimeConfig(), [])

  const confusion = useMemo(() => {
    // rows: what the user said it really was; columns: how many the detector got right/wrong
    const by = {}
    ;(stats.data?.breakdown ?? []).forEach(b => {
      by[b.user_label] ??= { right: 0, wrong: 0 }
      by[b.user_label][b.is_correct ? 'right' : 'wrong'] += b.count
    })
    return Object.entries(by).map(([label, v]) => ({ label: USER_LABEL_TEXT[label] ?? label, ...v, total: v.right + v.wrong }))
  }, [stats.data])

  if (stats.loading) return <PanelSkeleton h={260} />
  if (stats.error && !stats.data) return <Note kind="error" onRetry={stats.reload}>{stats.error}</Note>

  const s = stats.data
  const pool = config.data?.retraining_pool
  const pages = Math.max(1, Math.ceil((list.data?.total ?? 0) / PAGE))

  return (
    <>
      <p className="lede">
        Every time someone says a verdict was wrong, the file is kept so the detector can be retrained on it.
        {s.total === 0 && ' No feedback has come in yet.'}
      </p>

      <div className="grid grid-kpi">
        <Kpi label="Reports received" value={num(s.total)} />
        <Kpi label="Agreed with the detector" value={pct(s.agreement)} footnote={`${num(s.correct)} of ${num(s.total)}`} />
        <Kpi label="Said it was wrong" value={num(s.wrong)} footnote="Files saved for retraining" />
        <Kpi label="Retraining set" value={pool ? num(pool.real + pool.fake) : '—'} unit="files"
          footnote={pool ? `${num(pool.real)} real · ${num(pool.fake)} fake` : undefined} />
      </div>

      {s.total === 0 ? (
        <Panel><Empty icon={MessageSquareWarning} title="No feedback yet">
          After a check, the app and the Check media page ask “Was this verdict right?”. Answers will collect here.
        </Empty></Panel>
      ) : (
        <div className="grid grid-3-2">
          <Panel title="Recent reports" actions={<Switch checked={onlyWrong} onChange={v => { setOnlyWrong(v); setPage(0) }}>Only wrong verdicts</Switch>}>
            {list.error && !list.data ? <Note kind="error" onRetry={list.reload}>{list.error}</Note>
              : !list.data ? <PanelSkeleton h={200} />
              : list.data.records.length === 0 ? <Empty title="Nothing here">No reports match this filter.</Empty>
              : (
                <>
                  <div className="table-scroll">
                    <table>
                      <caption className="sr-only">User feedback on detector verdicts</caption>
                      <thead><tr><th scope="col">Detector said</th><th scope="col">Actually</th><th scope="col" className="hide-sm">Type</th><th scope="col">When</th></tr></thead>
                      <tbody>
                        {list.data.records.map(r => (
                          <tr key={r.id}>
                            <td><Verdict of={verdictOf({ label: r.predicted_label, fake_type: r.predicted_fake_type, is_deepfake: r.predicted_label !== 'REAL' && r.predicted_label !== 'AUTHENTIC' })} /></td>
                            <td><span style={{ fontWeight: 600 }}>{USER_LABEL_TEXT[r.user_label] ?? r.user_label}</span>{r.is_correct && <span className="muted"> (agreed)</span>}</td>
                            <td className="hide-sm">{r.media_type}{r.has_media ? ' · saved' : ''}</td>
                            <td title={stamp(r.created_at)} style={{ whiteSpace: 'nowrap' }}>{ago(r.created_at)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <div className="pager">
                    <span>{num(list.data.total)} reports</span>
                    <span style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                      <button className="btn" disabled={page === 0} onClick={() => setPage(p => p - 1)}><ChevronLeft size={16} aria-hidden="true" /> Previous</button>
                      <span>Page {page + 1} of {pages}</span>
                      <button className="btn" disabled={page + 1 >= pages} onClick={() => setPage(p => p + 1)}>Next <ChevronRight size={16} aria-hidden="true" /></button>
                    </span>
                  </div>
                </>
              )}
          </Panel>

          <Panel title="Accuracy by what it really was" hint="From user reports. Small samples swing a lot.">
            <ul style={{ listStyle: 'none', padding: 0, display: 'flex', flexDirection: 'column', gap: 16 }}>
              {confusion.map(c => (
                <li key={c.label}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 14, marginBottom: 4 }}>
                    <span>{c.label}</span>
                    <span><strong>{pct(c.right / c.total)}</strong> <span className="muted">of {c.total}</span></span>
                  </div>
                  <div className="score-track" aria-hidden="true" style={{ display: 'flex', overflow: 'hidden' }}>
                    <div style={{ width: `${(c.right / c.total) * 100}%`, background: 'var(--v-authentic)' }} />
                    <div style={{ flex: 1, background: 'var(--v-both)' }} />
                  </div>
                </li>
              ))}
            </ul>
            <div className="legend" style={{ marginTop: 14 }}>
              <span><i className="swatch" style={{ background: 'var(--v-authentic)' }} />Detector was right</span>
              <span><i className="swatch" style={{ background: 'var(--v-both)' }} />Detector was wrong</span>
            </div>
          </Panel>
        </div>
      )}
    </>
  )
}
