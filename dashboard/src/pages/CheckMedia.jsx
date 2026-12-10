// CheckMedia.jsx — run a photo or video through the detectors from the browser, then say if the verdict was right.
// Doubles as a demo tool and as a way to feed corrections back into retraining.

import { useCallback, useEffect, useRef, useState } from 'react'
import { Film, ImageIcon, ScanSearch, ThumbsDown, ThumbsUp, UploadCloud } from 'lucide-react'
import { checkImage, checkVideo, explainError, sendFeedback } from '../services/api'
import { USER_LABEL_TEXT, ms, pct, verdictOf, VERDICTS } from '../lib/format'
import { Note, Panel, Segmented, Switch, Verdict, useToast } from '../components/ui'

const MAX_MB = 100

export default function CheckMedia() {
  const [file, setFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [over, setOver] = useState(false)
  const [busy, setBusy] = useState(false)
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)
  const [opts, setOpts] = useState({ face: true, ai: true, mode: 'balanced', sensitivity: 'medium' })
  const input = useRef(null)

  const isVideo = file?.type.startsWith('video/')

  const choose = useCallback(f => {
    setResult(null)
    setError(null)
    if (!f) return
    if (!/^(image|video)\//.test(f.type)) return setError('Choose a photo (JPG, PNG, WebP) or a short video (MP4, MOV, WebM).')
    if (f.size > MAX_MB * 1024 * 1024) return setError(`That file is ${(f.size / 1048576).toFixed(0)} MB. The limit is ${MAX_MB} MB.`)
    setFile(f)
  }, [])

  useEffect(() => {
    if (!file) return undefined
    const url = URL.createObjectURL(file)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  // Paste an image straight from the clipboard.
  useEffect(() => {
    const onPaste = e => {
      const f = [...(e.clipboardData?.files ?? [])][0]
      if (f) choose(f)
    }
    document.addEventListener('paste', onPaste)
    return () => document.removeEventListener('paste', onPaste)
  }, [choose])

  const run = async () => {
    setBusy(true)
    setError(null)
    setResult(null)
    setProgress(0)
    try {
      const data = isVideo ? await checkVideo(file, opts, setProgress) : await checkImage(file, setProgress)
      setResult({ kind: isVideo ? 'video' : 'photo', data })
    } catch (e) {
      setError(explainError(e))
    } finally {
      setBusy(false)
    }
  }

  const reset = () => { setFile(null); setPreviewUrl(null); setResult(null); setError(null) }

  return (
    <>
      <p className="lede">Check a photo or short video with the same detectors the app uses. Results are saved to the detection history.</p>

      {error && <Note kind="error">{error}</Note>}

      <div className="grid grid-2" style={{ alignItems: 'start' }}>
        <Panel title="1. Choose a file">
          {!file ? (
            <div
              className="dropzone" data-over={over} role="button" tabIndex={0}
              onClick={() => input.current?.click()}
              onKeyDown={e => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), input.current?.click())}
              onDragOver={e => { e.preventDefault(); setOver(true) }}
              onDragLeave={() => setOver(false)}
              onDrop={e => { e.preventDefault(); setOver(false); choose(e.dataTransfer.files[0]) }}
            >
              <UploadCloud size={36} aria-hidden="true" />
              <strong>Drop a file here, or click to browse</strong>
              <span>Photos and videos up to {MAX_MB} MB. You can also paste an image.</span>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              {isVideo
                ? <video className="preview" src={previewUrl} controls muted playsInline />
                : <img className="preview" src={previewUrl} alt={`Preview of ${file.name}`} />}
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 14 }}>
                {isVideo ? <Film size={16} aria-hidden="true" /> : <ImageIcon size={16} aria-hidden="true" />}
                <span style={{ overflowWrap: 'anywhere' }}>{file.name}</span>
                <span className="muted">{(file.size / 1048576).toFixed(1)} MB</span>
                <button className="btn btn-quiet" style={{ marginLeft: 'auto' }} onClick={reset} disabled={busy}>Choose another</button>
              </div>
            </div>
          )}
          <input ref={input} type="file" accept="image/*,video/*" hidden onChange={e => { choose(e.target.files[0]); e.target.value = '' }} />
        </Panel>

        <Panel title="2. Run the check">
          {isVideo && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14, marginBottom: 16 }}>
              <div className="field">
                <span className="label">Look for</span>
                <div style={{ display: 'flex', gap: 20, flexWrap: 'wrap' }}>
                  <Switch checked={opts.face} onChange={face => setOpts(o => ({ ...o, face }))}>Face swaps</Switch>
                  <Switch checked={opts.ai} onChange={ai => setOpts(o => ({ ...o, ai }))}>AI-generated video</Switch>
                </div>
              </div>
              <div className="field">
                <span className="label">Thoroughness</span>
                <Segmented label="Thoroughness" value={opts.mode} onChange={mode => setOpts(o => ({ ...o, mode }))}
                  options={[{ value: 'fast', label: 'Fast' }, { value: 'balanced', label: 'Balanced' }, { value: 'accurate', label: 'Thorough' }]} />
                <span className="hint">Thorough reads more frames and takes longer.</span>
              </div>
              <div className="field">
                <span className="label">Sensitivity</span>
                <Segmented label="Sensitivity" value={opts.sensitivity} onChange={sensitivity => setOpts(o => ({ ...o, sensitivity }))}
                  options={[{ value: 'low', label: 'Low' }, { value: 'medium', label: 'Medium' }, { value: 'high', label: 'High' }]} />
                <span className="hint">High flags more, including some real clips.</span>
              </div>
            </div>
          )}
          {!isVideo && <p className="muted" style={{ marginBottom: 16 }}>Photos are checked for face manipulation and AI generation together.</p>}

          <button className="btn btn-primary" onClick={run} disabled={!file || busy || (isVideo && !opts.face && !opts.ai)}>
            <ScanSearch size={16} aria-hidden="true" /> {busy ? (progress < 1 ? `Uploading ${Math.round(progress * 100)}%` : 'Analysing…') : 'Check this file'}
          </button>
          {isVideo && !opts.face && !opts.ai && <p className="hint" role="alert" style={{ color: 'var(--v-both)', marginTop: 8 }}>Turn on at least one detector.</p>}
          {busy && progress >= 1 && <p className="muted" style={{ marginTop: 10 }} role="status">Videos can take up to a minute.</p>}
        </Panel>
      </div>

      {result && <Result result={result} file={file} />}
    </>
  )
}

function Result({ result, file }) {
  const { kind, data } = result
  const key = verdictOf(kind === 'video' ? data : { label: data.label, is_deepfake: data.is_deepfake, fake_type: data.fake_type })
  const scores = kind === 'video'
    ? [
        data.face?.enabled && { label: 'Face manipulation', value: data.face.score, threshold: data.face.threshold, note: data.face.note },
        data.ai?.enabled && { label: 'AI-generated', value: data.ai.score, threshold: data.ai.threshold, note: data.ai.note },
      ]
    : [
        { label: 'Face manipulation', value: data.confidence, threshold: data.threshold },
        { label: 'AI-generated', value: data.ai_frame_score ?? data.ai_generated_score, threshold: null },
      ]

  return (
    <Panel title="Result" aria-live="polite">
      <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap' }}>
          <span style={{ fontSize: 24, fontWeight: 700, letterSpacing: '-0.02em', color: VERDICTS[key].css }}>{headline(kind, data, key)}</span>
          <Verdict of={key} />
          <span className="muted">
            {kind === 'video' ? `${data.frames_read} frames read · ${(data.latency_s ?? 0).toFixed(1)} s` : ms(data.inference_time_ms)}
          </span>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {scores.filter(Boolean).map(s => <ScoreRow key={s.label} {...s} />)}
        </div>

        {(data.notes || data.headline) && <p className="muted" style={{ maxWidth: '70ch' }}>{kind === 'video' ? data.headline : data.notes}</p>}
        {kind === 'photo' && data.quality_valid === false && (
          <Note kind="warn">The image quality was too low for a reliable read{data.quality_rejection_reason ? `: ${data.quality_rejection_reason}` : '.'}</Note>
        )}

        <Feedback kind={kind} data={data} verdictKey={key} file={file} />
      </div>
    </Panel>
  )
}

function headline(kind, data, key) {
  if (kind === 'video' && data.headline) return data.headline
  return { authentic: 'Looks authentic', ai: 'Likely AI-generated', face: 'Likely face deepfake', both: 'Face manipulation and AI generation', flagged: 'Flagged as fake', uncertain: 'Not enough evidence', noface: 'No face found' }[key]
}

function ScoreRow({ label, value, threshold, note }) {
  const flagged = value != null && threshold != null && value >= threshold
  return (
    <div>
      <div className="score-row">
        <span>{label}</span>
        <div className="score-track" role="img" aria-label={`${label}: ${value == null ? 'not available' : pct(value)}${threshold != null ? `, flags at ${pct(threshold)}` : ''}`}>
          <div className="score-fill" style={{ width: `${(value ?? 0) * 100}%`, background: flagged ? 'var(--v-face)' : 'var(--v-authentic)' }} />
          {threshold != null && <span className="score-mark" style={{ left: `${threshold * 100}%` }} />}
        </div>
        <strong>{value == null ? '—' : pct(value)}</strong>
      </div>
      {(note || threshold != null) && (
        <div className="hint muted" style={{ marginLeft: 142, marginTop: 2 }}>
          {threshold != null && <>Flags at {pct(threshold)}. </>}{note}
        </div>
      )}
    </div>
  )
}

function Feedback({ kind, data, verdictKey, file }) {
  const toast = useToast()
  const [sent, setSent] = useState(null)
  const [busy, setBusy] = useState(false)
  const [picking, setPicking] = useState(false)

  const submit = async userLabel => {
    setBusy(true)
    try {
      const predicted = { authentic: 'REAL', ai: 'AI_GENERATED', face: 'FACE_DEEPFAKE', both: 'DEEPFAKE', flagged: 'DEEPFAKE', uncertain: 'REAL', noface: 'REAL' }[verdictKey]
      const r = await sendFeedback({
        user_label: userLabel,
        predicted_label: predicted,
        predicted_fake_type: ['ai', 'face'].includes(verdictKey) ? predicted : verdictKey === 'both' ? 'BOTH' : null,
        media_type: kind === 'video' ? 'video' : 'photo',
        detection_id: data.record_id,
        scores: kind === 'video' ? { face: data.face?.score, ai: data.ai?.score } : { face: data.confidence, ai: data.ai_frame_score },
        file,
      })
      setSent(r)
      toast(r.is_correct ? 'Thanks, that confirms the verdict.' : 'Thanks, your correction was saved for retraining.')
    } catch (e) {
      toast(explainError(e))
    } finally {
      setBusy(false)
    }
  }

  if (sent) {
    return <Note>{sent.is_correct ? 'You confirmed this verdict.' : `Saved as a correction${sent.media_saved ? ' and added to the retraining set' : ''}.`}</Note>
  }
  const decisive = ['authentic', 'ai', 'face', 'both'].includes(verdictKey)
  return (
    <div style={{ borderTop: '1px solid var(--rule)', paddingTop: 16 }}>
      <p style={{ fontWeight: 600, marginBottom: 10 }}>{decisive ? 'Was this verdict right?' : 'Help the detector learn'}</p>
      {decisive && !picking ? (
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <button className="btn" disabled={busy} onClick={() => submit(verdictKey === 'authentic' ? 'REAL' : verdictKey === 'ai' ? 'AI_GENERATED' : 'FACE_DEEPFAKE')}>
            <ThumbsUp size={16} aria-hidden="true" /> Yes, correct
          </button>
          <button className="btn" disabled={busy} onClick={() => setPicking(true)}>
            <ThumbsDown size={16} aria-hidden="true" /> No, it’s wrong
          </button>
        </div>
      ) : (
        <div className="field">
          <span className="label">What is it actually?</span>
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            {Object.entries(USER_LABEL_TEXT).map(([value, label]) => (
              <button key={value} className="btn" disabled={busy} onClick={() => submit(value)}>{label}</button>
            ))}
            {decisive && <button className="btn btn-quiet" onClick={() => setPicking(false)}>Cancel</button>}
          </div>
          <span className="hint">The file is stored on the server so the detector can learn from it.</span>
        </div>
      )}
    </div>
  )
}
