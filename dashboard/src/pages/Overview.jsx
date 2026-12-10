// Overview.jsx — "is it healthy, what is it catching, where might it be wrong" on one screen.

import { useMemo, useState } from 'react'
import { ScanSearch } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { format } from 'date-fns'
import usePolling from '../hooks/usePolling'
import useColors from '../hooks/useColors'
import { usePrefs } from '../prefs'
import { getFeedbackStats, getHistory, getSummary, getTimeseries } from '../services/api'
import { ms, num, pct, rangeLabel, toDate } from '../lib/format'
import { Empty, Kpi, Note, Panel, PanelSkeleton, Switch } from '../components/ui'
import FilmStrip from '../components/FilmStrip'

const TYPE_LABEL = { FACE_DEEPFAKE: 'Face deepfake', AI_GENERATED: 'AI-generated', BOTH: 'Face + AI', UNSPECIFIED: 'Type not recorded' }

export default function Overview() {
  const { hours } = usePrefs()
  const summary = usePolling(() => getSummary(hours), [hours], { report: true })
  const series = usePolling(() => getTimeseries(hours), [hours])
  const recent = usePolling(() => getHistory({ limit: 120 }), [])
  const feedback = usePolling(() => getFeedbackStats(), [])

  if (summary.loading) {
    return (
      <>
        <PanelSkeleton h={40} />
        <div className="grid grid-kpi"><PanelSkeleton h={60} /><PanelSkeleton h={60} /><PanelSkeleton h={60} /><PanelSkeleton h={60} /></div>
        <PanelSkeleton h={160} />
      </>
    )
  }
  if (summary.error && !summary.data) return <Note kind="error" onRetry={summary.reload}>{summary.error}</Note>

  const cur = summary.data.current
  const prev = summary.data.previous
  const span = rangeLabel(hours)
  const rateDelta = cur.flag_rate != null && prev.flag_rate != null ? cur.flag_rate - prev.flag_rate : null
  const latDelta = cur.latency_p50_ms != null && prev.latency_p50_ms != null ? cur.latency_p50_ms - prev.latency_p50_ms : null
  const checkDelta = prev.checks ? (cur.checks - prev.checks) / prev.checks : null

  return (
    <>
      {summary.error && <Note kind="warn" onRetry={summary.reload}>{summary.error} Showing the last data we received.</Note>}

      <p className="lede">
        {cur.checks === 0 ? (
          <>Nothing has been checked in the last {span}. Run a check from the app, or try one here.</>
        ) : (
          <>
            In the last {span}, TrueFrame-X ran <strong>{num(cur.checks)} checks</strong> and flagged{' '}
            <strong>{num(cur.flagged)}</strong> as fake{cur.flag_rate != null && <> (<strong>{pct(cur.flag_rate, 1)}</strong> of those with a clear verdict)</>}.
          </>
        )}
      </p>

      <div className="grid grid-kpi">
        <Kpi label="Checks run" value={num(cur.checks)} delta={checkDelta} deltaFormat={v => pct(v)} goodWhen="neutral"
          footnote={`${num(cur.no_face)} had no face · ${num(cur.uncertain)} uncertain`} />
        <Kpi label="Flagged as fake" value={num(cur.flagged)} delta={rateDelta} deltaFormat={v => `${(v * 100).toFixed(1)} pts`} goodWhen="neutral"
          footnote={`${num(cur.authentic)} judged authentic`} />
        <Kpi label="Typical response time" value={ms(cur.latency_p50_ms)} delta={latDelta} deltaFormat={v => ms(v)} goodWhen="down"
          footnote={`Slowest 5%: ${ms(cur.latency_p95_ms)}`} />
        <FeedbackKpi stats={feedback.data} />
      </div>

      <Panel title="Latest checks" hint="Each bar is one check, newest on the right. Height shows how strongly the detector suspected a fake.">
        {recent.error && !recent.data ? <Note kind="error" onRetry={recent.reload}>{recent.error}</Note>
          : !recent.data ? <PanelSkeleton h={150} />
          : recent.data.records.length === 0 ? <Empty title="No checks yet">Checks appear here as soon as the app or this dashboard analyses something.</Empty>
          : <FilmStrip records={[...recent.data.records].reverse()} />}
      </Panel>

      <div className="grid grid-3-2">
        <Panel title="Checks over time" hint={`Per ${series.data?.step_hours === 24 ? 'day' : series.data?.step_hours === 6 ? '6 hours' : 'hour'}, last ${span}`}>
          <Trend series={series} />
        </Panel>
        <div className="grid" style={{ alignContent: 'start' }}>
          <Panel title="What was flagged">
            <FlagBreakdown byType={cur.by_fake_type} total={cur.flagged} />
          </Panel>
          <Panel title="Where checks come from">
            <Sources items={summary.data.top_sources} total={cur.checks} />
          </Panel>
        </div>
      </div>
    </>
  )
}

function FeedbackKpi({ stats }) {
  if (!stats) return <PanelSkeleton h={50} />
  const a = stats.agreement
  return (
    <Kpi label="Users agreeing with verdicts" value={a == null ? '—' : pct(a)}
      footnote={stats.total ? `${stats.wrong} of ${stats.total} reports said the verdict was wrong` : 'No feedback yet'} />
  )
}

function Trend({ series }) {
  const c = useColors()
  const [asTable, setAsTable] = useState(false)
  const points = useMemo(() => (series.data?.points ?? []).map(p => ({
    ...p, label: format(toDate(p.t), series.data.step_hours === 24 ? 'd MMM' : series.data.step_hours === 6 ? 'd MMM HH:00' : 'HH:00'),
  })), [series.data])

  if (series.error && !series.data) return <Note kind="error" onRetry={series.reload}>{series.error}</Note>
  if (!series.data) return <PanelSkeleton h={240} />
  if (!points.some(p => p.authentic + p.flagged + p.uncertain + p.no_face > 0)) {
    return <Empty icon={ScanSearch} title="No checks in this period">Pick a longer range, or run a check from the Check media page.</Empty>
  }

  return (
    <>
      <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8, marginBottom: 8 }}>
        <div className="legend">
          <span><i className="swatch" style={{ background: c.authentic }} />Authentic</span>
          <span><i className="swatch" style={{ background: c.face }} />Flagged</span>
          <span><i className="swatch" style={{ background: c.neutral }} />Uncertain or no face</span>
        </div>
        <Switch checked={asTable} onChange={setAsTable}>Show as table</Switch>
      </div>
      {asTable ? (
        <div className="table-scroll" style={{ maxHeight: 280, overflowY: 'auto' }}>
          <table>
            <thead><tr><th>Period</th><th className="num">Authentic</th><th className="num">Flagged</th><th className="num">Uncertain / no face</th></tr></thead>
            <tbody>{points.map(p => (
              <tr key={p.t}><td>{p.label}</td><td className="num">{p.authentic}</td><td className="num">{p.flagged}</td><td className="num">{p.uncertain + p.no_face}</td></tr>
            ))}</tbody>
          </table>
        </div>
      ) : (
        <div role="img" aria-label={`Stacked bar chart of checks per period over the last ${points.length} periods. Switch on “Show as table” for the numbers.`}>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={points.map(p => ({ ...p, other: p.uncertain + p.no_face }))} margin={{ top: 6, right: 4, left: -18, bottom: 0 }}>
              <CartesianGrid vertical={false} stroke={c.rule} />
              <XAxis dataKey="label" tick={{ fill: c.ink3, fontSize: 12 }} tickLine={false} axisLine={{ stroke: c.rule }} minTickGap={24} />
              <YAxis allowDecimals={false} tick={{ fill: c.ink3, fontSize: 12 }} tickLine={false} axisLine={false} />
              <Tooltip cursor={{ fill: c.rule, opacity: 0.4 }} contentStyle={{ background: c.panel, border: `1px solid ${c.rule}`, borderRadius: 8, color: c.ink }} />
              <Bar dataKey="authentic" name="Authentic" stackId="a" fill={c.authentic} isAnimationActive={false} />
              <Bar dataKey="flagged" name="Flagged" stackId="a" fill={c.face} isAnimationActive={false} />
              <Bar dataKey="other" name="Uncertain or no face" stackId="a" fill={c.neutral} radius={[3, 3, 0, 0]} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </>
  )
}

function Bars({ rows, total, colour }) {
  return (
    <ul style={{ listStyle: 'none', padding: 0, display: 'flex', flexDirection: 'column', gap: 12 }}>
      {rows.map(r => (
        <li key={r.label}>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 14, marginBottom: 4, gap: 12 }}>
            <span style={{ overflowWrap: 'anywhere' }}>{r.label}</span>
            <span style={{ fontWeight: 600 }}>{num(r.count)}</span>
          </div>
          <div className="score-track" aria-hidden="true">
            <div className="score-fill" style={{ width: `${total ? Math.max(2, (r.count / total) * 100) : 0}%`, background: r.colour ?? colour }} />
          </div>
        </li>
      ))}
    </ul>
  )
}

function FlagBreakdown({ byType, total }) {
  const colourOf = { FACE_DEEPFAKE: 'var(--v-face)', AI_GENERATED: 'var(--v-ai)', BOTH: 'var(--v-both)', UNSPECIFIED: 'var(--v-neutral)' }
  const rows = Object.entries(byType ?? {}).sort((a, b) => b[1] - a[1])
    .map(([k, count]) => ({ label: TYPE_LABEL[k] ?? k, count, colour: colourOf[k] }))
  if (!rows.length) return <p className="muted">Nothing was flagged in this period.</p>
  return <Bars rows={rows} total={total} />
}

function Sources({ items, total }) {
  if (!items?.length) return <p className="muted">No checks in this period.</p>
  return <Bars rows={items.map(i => ({ label: i.source, count: i.count }))} total={total} colour="var(--accent)" />
}
