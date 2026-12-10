// Detections.jsx — every check, filterable and exportable, with a detail drawer.

import { useEffect, useMemo, useRef, useState } from 'react'
import { ChevronLeft, ChevronRight, Download, Search } from 'lucide-react'
import usePolling from '../hooks/usePolling'
import { getHistory } from '../services/api'
import { ms, num, pct, stamp, ago, toCsv, download, verdictOf, VERDICTS } from '../lib/format'
import { Drawer, Empty, Meter, Note, Panel, PanelSkeleton, Switch, Verdict } from '../components/ui'

const PAGE = 25
const FILTERS = [
  { id: 'all', label: 'All', params: {} },
  { id: 'fake', label: 'Flagged', params: { only_deepfakes: true } },
  { id: 'REAL', label: 'Authentic', params: { label: 'REAL' } },
  { id: 'UNCERTAIN', label: 'Uncertain', params: { label: 'UNCERTAIN' } },
  { id: 'NO_FACE', label: 'No face', params: { label: 'NO_FACE' } },
]
const WINDOWS = [
  { id: 0, label: 'All time' },
  { id: 24, label: 'Last 24 hours' },
  { id: 168, label: 'Last 7 days' },
  { id: 720, label: 'Last 30 days' },
]

export default function Detections() {
  const [filter, setFilter] = useState('all')
  const [span, setSpan] = useState(0)
  const [query, setQuery] = useState('')
  const [debounced, setDebounced] = useState('')
  const [page, setPage] = useState(0)
  const [live, setLive] = useState(true)
  const [open, setOpen] = useState(null)
  const searchRef = useRef(null)

  useEffect(() => {
    const t = setTimeout(() => { setDebounced(query.trim()); setPage(0) }, 300)
    return () => clearTimeout(t)
  }, [query])

  // "/" jumps to search, like most data tools.
  useEffect(() => {
    const onKey = e => {
      if (e.key === '/' && !/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) {
        e.preventDefault()
        searchRef.current?.focus()
      }
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [])

  const params = useMemo(() => ({
    ...FILTERS.find(f => f.id === filter).params,
    ...(span ? { hours: span } : {}),
    ...(debounced ? { q: debounced } : {}),
    skip: page * PAGE,
    limit: PAGE,
  }), [filter, span, debounced, page])

  const { data, error, loading, reload } = usePolling(() => getHistory(params), [JSON.stringify(params)], { report: true, every: live ? 8 : 0 })

  const exportCsv = async () => {
    const all = await getHistory({ ...params, skip: 0, limit: 200 })
    const csv = toCsv(all.records, [
      { header: 'id', value: r => r.id },
      { header: 'time_utc', value: r => r.created_at },
      { header: 'verdict', value: r => VERDICTS[verdictOf(r)].label },
      { header: 'fake_score', value: r => r.confidence },
      { header: 'source', value: r => r.source_app },
      { header: 'faces', value: r => r.faces_detected },
      { header: 'latency_ms', value: r => r.inference_time_ms },
      { header: 'model', value: r => r.model_version },
    ])
    download(`detections-${new Date().toISOString().slice(0, 10)}.csv`, csv)
  }

  const total = data?.total ?? 0
  const pages = Math.max(1, Math.ceil(total / PAGE))

  return (
    <>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'center' }}>
        <div className="search">
          <Search size={18} aria-hidden="true" />
          <input ref={searchRef} className="input" type="search" value={query} onChange={e => setQuery(e.target.value)}
            placeholder="Search source or device (press /)" aria-label="Search by source or device" />
        </div>
        <select className="select" style={{ width: 'auto' }} value={span} onChange={e => { setSpan(Number(e.target.value)); setPage(0) }} aria-label="Time window">
          {WINDOWS.map(w => <option key={w.id} value={w.id}>{w.label}</option>)}
        </select>
        <Switch checked={live} onChange={setLive}>Update automatically</Switch>
        <button className="btn" onClick={exportCsv} style={{ marginLeft: 'auto' }}>
          <Download size={16} aria-hidden="true" /> Export CSV
        </button>
      </div>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }} role="group" aria-label="Verdict filter">
        {FILTERS.map(f => (
          <button key={f.id} className="chip" aria-pressed={filter === f.id} onClick={() => { setFilter(f.id); setPage(0) }}>{f.label}</button>
        ))}
      </div>

      {error && <Note kind={data ? 'warn' : 'error'} onRetry={reload}>{error}{data && ' Showing the last data we received.'}</Note>}

      {loading ? <PanelSkeleton h={420} /> : data && (
        <>
          <div className="table-scroll">
            <table>
              <caption className="sr-only">Detection history, newest first</caption>
              <thead>
                <tr>
                  <th scope="col">Verdict</th>
                  <th scope="col">Fake score</th>
                  <th scope="col">Source</th>
                  <th scope="col" className="hide-sm">Faces</th>
                  <th scope="col" className="num hide-sm">Time taken</th>
                  <th scope="col">When</th>
                </tr>
              </thead>
              <tbody>
                {data.records.length === 0 ? (
                  <tr><td colSpan={6}>
                    <Empty title="No detections match">
                      {filter !== 'all' || debounced || span ? 'Try removing a filter or widening the time window.' : 'Run a check from the app or the Check media page and it will show up here.'}
                    </Empty>
                  </td></tr>
                ) : data.records.map(r => {
                  const v = verdictOf(r)
                  return (
                    <tr key={r.id} data-clickable="true" onClick={() => setOpen(r)}>
                      <td><Verdict of={v} /></td>
                      <td><Meter value={r.confidence} colour={VERDICTS[v].css} /></td>
                      <td>
                        <button className="row-btn" onClick={e => { e.stopPropagation(); setOpen(r) }}>
                          {r.source_app || 'Unknown'}<span className="sr-only">, open details for check {r.id}</span>
                        </button>
                      </td>
                      <td className="hide-sm">{r.faces_detected}</td>
                      <td className="num hide-sm">{ms(r.inference_time_ms)}</td>
                      <td title={stamp(r.created_at)} style={{ whiteSpace: 'nowrap' }}>{ago(r.created_at)}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          <div className="pager">
            <span>{total ? `Showing ${page * PAGE + 1}–${Math.min(total, (page + 1) * PAGE)} of ${num(total)}` : ''}</span>
            <span style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
              <button className="btn" disabled={page === 0} onClick={() => setPage(p => p - 1)}>
                <ChevronLeft size={16} aria-hidden="true" /> Previous
              </button>
              <span>Page {page + 1} of {pages}</span>
              <button className="btn" disabled={page + 1 >= pages} onClick={() => setPage(p => p + 1)}>
                Next <ChevronRight size={16} aria-hidden="true" />
              </button>
            </span>
          </div>
        </>
      )}

      {open && <RecordDrawer record={open} onClose={() => setOpen(null)} />}
    </>
  )
}

function RecordDrawer({ record: r, onClose }) {
  const v = verdictOf(r)
  const rows = [
    ['Time', stamp(r.created_at) + ' (your time zone)'],
    ['Fake score', pct(r.confidence, 1)],
    ['AI-frame score', r.ai_frame_score != null ? pct(r.ai_frame_score, 1) : 'Not recorded'],
    ['Source', r.source_app || 'Unknown'],
    ['Device', r.device_id || 'Not recorded'],
    ['Faces found', r.faces_detected],
    ['Time taken', ms(r.inference_time_ms)],
    ['Model', r.model_version],
    ['Record', `#${r.id}`],
  ]
  return (
    <Drawer title={`Check #${r.id}`} onClose={onClose}>
      <div><Verdict of={v} /></div>
      <Panel className="" hint="How strongly the detector suspects a fake. Higher means more likely fake.">
        <div className="score-track" aria-hidden="true" style={{ marginTop: 8 }}>
          <div className="score-fill" style={{ width: `${(r.confidence ?? 0) * 100}%`, background: VERDICTS[v].css }} />
        </div>
      </Panel>
      <dl className="dl">
        {rows.map(([k, val]) => (<div key={k} style={{ display: 'contents' }}><dt>{k}</dt><dd>{val}</dd></div>))}
      </dl>
    </Drawer>
  )
}
