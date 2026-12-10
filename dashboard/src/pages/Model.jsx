// Model.jsx — what the detectors are, where they flag, and (when available) how they scored offline.

import { Cpu, FlaskConical } from 'lucide-react'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import usePolling from '../hooks/usePolling'
import useColors from '../hooks/useColors'
import { getEvaluation, getRuntimeConfig, getTrainingHistory } from '../services/api'
import { duration, num, pct } from '../lib/format'
import { Empty, Kpi, Note, Panel, PanelSkeleton } from '../components/ui'

export default function Model() {
  const cfg = usePolling(() => getRuntimeConfig(), [], { report: true })
  const evaluation = usePolling(() => getEvaluation().catch(e => (e.response?.status === 404 ? null : Promise.reject(e))), [])
  const training = usePolling(() => getTrainingHistory().catch(e => (e.response?.status === 404 ? null : Promise.reject(e))), [])

  if (cfg.loading) return <PanelSkeleton h={300} />
  if (cfg.error && !cfg.data) return <Note kind="error" onRetry={cfg.reload}>{cfg.error}</Note>
  const c = cfg.data

  return (
    <>
      <p className="lede">
        Two detectors run side by side: one looks for <strong>manipulated faces</strong>, the other for
        <strong> AI-generated frames</strong>. Each flags a check when its score reaches its own threshold.
      </p>

      <div className="grid grid-kpi">
        <Kpi label="Running on" value={c.device === 'cuda' ? 'GPU' : 'CPU'} footnote={c.gpu ?? 'No graphics card found'} />
        <Kpi label="Server uptime" value={duration(c.uptime_s)} footnote={`Version ${c.app.version}`} />
        <Kpi label="Face detector" value={c.face_detector.model} footnote={c.face_detector.checkpoint} />
        <Kpi label="AI-frame detector" value={c.ai_detector.enabled ? 'On' : 'Off'} footnote={`Flags at ${pct(c.ai_detector.threshold)}`} />
      </div>

      <Panel title="Where the face detector draws the line" hint="Scores below the first mark are called authentic, between the marks are uncertain, and at or above the last mark are flagged.">
        <Ladder bands={c.bands} flag={c.face_detector.threshold} />
        <p className="muted">
          Videos are judged on the median score across frames, flagged at {pct(c.face_detector.video_threshold)} for faces and {pct(c.ai_detector.video_threshold)} for AI generation.
          Raising a threshold means fewer real clips are wrongly flagged, but more fakes slip through.
        </p>
      </Panel>

      <div className="grid grid-2">
        <Panel title="Offline evaluation" hint="Measured on a held-out test set, not on live traffic.">
          {evaluation.loading ? <PanelSkeleton h={140} />
            : evaluation.error ? <Note kind="error" onRetry={evaluation.reload}>{evaluation.error}</Note>
            : !evaluation.data ? (
              <Empty icon={FlaskConical} title="No evaluation results yet">
                Run <code>python training/evaluate.py</code> in the backend folder and the scores and confusion matrix will appear here.
              </Empty>
            ) : <Evaluation e={evaluation.data} />}
        </Panel>

        <Panel title="Training history" hint="How the model improved epoch by epoch.">
          {training.loading ? <PanelSkeleton h={140} />
            : training.error ? <Note kind="error" onRetry={training.reload}>{training.error}</Note>
            : !training.data ? (
              <Empty icon={Cpu} title="No training history yet">The curve appears here after a training run saves its history file.</Empty>
            ) : <Curve history={training.data} />}
        </Panel>
      </div>
    </>
  )
}

function Ladder({ bands, flag }) {
  const marks = [
    { at: bands.real_below, label: `${pct(bands.real_below)}` },
    { at: bands.uncertain_until, label: `${pct(bands.uncertain_until)}` },
    { at: flag, label: `${pct(flag)}` },
  ]
  return (
    <div role="img" aria-label={`Authentic below ${pct(bands.real_below)}, uncertain up to ${pct(flag)}, flagged from ${pct(flag)}`}>
      <div className="ladder">
        <div className="ladder-bar">
          <div style={{ width: `${bands.real_below * 100}%`, background: 'var(--v-authentic)' }} />
          <div style={{ width: `${(flag - bands.real_below) * 100}%`, background: 'var(--v-neutral)' }} />
          <div style={{ flex: 1, background: 'var(--v-face)' }} />
        </div>
        {marks.map(m => <span key={m.at} className="ladder-tick" style={{ left: `${m.at * 100}%` }}>{m.label}</span>)}
      </div>
      <div className="legend" style={{ marginBottom: 14 }}>
        <span><i className="swatch" style={{ background: 'var(--v-authentic)' }} />Authentic</span>
        <span><i className="swatch" style={{ background: 'var(--v-neutral)' }} />Uncertain</span>
        <span><i className="swatch" style={{ background: 'var(--v-face)' }} />Flagged</span>
      </div>
    </div>
  )
}

function Evaluation({ e }) {
  const m = e.metrics ?? {}
  const cm = e.confusion_matrix
  const cells = cm && [
    ['Real, called real', cm.true_negative, 'good'], ['Real, flagged', cm.false_positive, 'bad'],
    ['Fake, missed', cm.false_negative, 'bad'], ['Fake, caught', cm.true_positive, 'good'],
  ]
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <p className="muted">{e.model} on {e.dataset}</p>
      <div className="grid" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(110px, 1fr))', gap: 12 }}>
        {[['Accuracy', m.accuracy], ['Precision', m.precision], ['Recall', m.recall], ['F1', m.f1_score], ['AUC', m.auc_roc]].map(([k, v]) => (
          <div key={k}><div className="muted">{k}</div><div style={{ fontSize: 22, fontWeight: 700 }}>{v == null ? '—' : pct(v, 1)}</div></div>
        ))}
      </div>
      {cells && (
        <div role="table" aria-label="Confusion matrix" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
          {cells.map(([label, n, tone]) => (
            <div role="cell" key={label} style={{ padding: 14, borderRadius: 8, background: tone === 'good' ? 'var(--v-authentic-soft)' : 'var(--v-both-soft)' }}>
              <div style={{ fontSize: 24, fontWeight: 700, color: tone === 'good' ? 'var(--v-authentic)' : 'var(--v-both)' }}>{num(n)}</div>
              <div style={{ fontSize: 13 }}>{label}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function Curve({ history }) {
  const c = useColors()
  const rows = Array.isArray(history) ? history : history.history ?? history.epochs ?? []
  if (!rows.length) return <Empty title="History is empty" />
  const valueKey = ['auc', 'val_acc', 'val_accuracy', 'bal_acc'].find(k => rows[0][k] != null)
  const lossKey = ['train_loss', 'loss'].find(k => rows[0][k] != null)
  return (
    <div role="img" aria-label={`Training curves over ${rows.length} epochs`}>
      <ResponsiveContainer width="100%" height={240}>
        <LineChart data={rows} margin={{ top: 6, right: 8, left: -12, bottom: 0 }}>
          <CartesianGrid vertical={false} stroke={c.rule} />
          <XAxis dataKey="epoch" tick={{ fill: c.ink3, fontSize: 12 }} tickLine={false} axisLine={{ stroke: c.rule }} label={{ value: 'Epoch', position: 'insideBottomRight', offset: -2, fill: c.ink3, fontSize: 12 }} />
          <YAxis tick={{ fill: c.ink3, fontSize: 12 }} tickLine={false} axisLine={false} />
          <Tooltip contentStyle={{ background: c.panel, border: `1px solid ${c.rule}`, borderRadius: 8, color: c.ink }} />
          {valueKey && <Line type="monotone" dataKey={valueKey} name={valueKey === 'auc' ? 'Validation AUC' : valueKey} stroke={c.authentic} strokeWidth={2.5} dot={false} />}
          {lossKey && <Line type="monotone" dataKey={lossKey} name="Training loss" stroke={c.face} strokeWidth={2.5} strokeDasharray="6 4" dot={false} />}
        </LineChart>
      </ResponsiveContainer>
      <div className="legend">
        <span>Epochs, left to right</span>
        {valueKey && <span><i className="swatch" style={{ background: c.authentic }} />Validation score (solid)</span>}
        {lossKey && <span><i className="swatch" style={{ background: c.face }} />Training loss (dashed)</span>}
      </div>
    </div>
  )
}
