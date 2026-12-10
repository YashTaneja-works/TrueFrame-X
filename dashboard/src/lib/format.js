// format.js — number/time formatting and the single definition of what a "verdict" is.

import { formatDistanceToNowStrict, format } from 'date-fns'

/** Backend timestamps are UTC; add the Z if an older endpoint left it off. */
export const toDate = iso => (iso ? new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : `${iso}Z`) : null)

export const ago = iso => (iso ? `${formatDistanceToNowStrict(toDate(iso))} ago` : '—')
export const stamp = iso => (iso ? format(toDate(iso), 'd MMM yyyy, HH:mm:ss') : '—')

export const num = n => (n == null ? '—' : Number(n).toLocaleString())
export const pct = (n, digits = 0) => (n == null ? '—' : `${(n * 100).toFixed(digits)}%`)
export const ms = n => (n == null ? '—' : n >= 1000 ? `${(n / 1000).toFixed(1)} s` : `${Math.round(n)} ms`)

export function duration(seconds) {
  if (seconds == null) return '—'
  const d = Math.floor(seconds / 86400)
  const h = Math.floor((seconds % 86400) / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  return d ? `${d}d ${h}h` : h ? `${h}h ${m}m` : `${m}m`
}

export const RANGES = [
  { hours: 24, label: '24 hours' },
  { hours: 168, label: '7 days' },
  { hours: 720, label: '30 days' },
]
export const rangeLabel = hours => RANGES.find(r => r.hours === hours)?.label ?? `${hours} hours`

/**
 * Verdict vocabulary shared by every screen. The key drives colour and icon, `label` is what people read.
 */
export const VERDICTS = {
  authentic: { label: 'Authentic', css: 'var(--v-authentic)' },
  ai: { label: 'AI-generated', css: 'var(--v-ai)' },
  face: { label: 'Face deepfake', css: 'var(--v-face)' },
  both: { label: 'Face + AI', css: 'var(--v-both)' },
  flagged: { label: 'Flagged as fake', css: 'var(--v-both)' },
  uncertain: { label: 'Uncertain', css: 'var(--v-neutral)' },
  noface: { label: 'No face found', css: 'var(--v-neutral)' },
}

/** Accepts a history record, a photo result ({ label, fake_type }) or a video result ({ state }). */
export function verdictOf(r) {
  const state = (r.state || '').toUpperCase()
  if (state) {
    return { AUTHENTIC: 'authentic', AI_GENERATED: 'ai', FACE_DEEPFAKE: 'face', INSUFFICIENT: 'uncertain' }[state] ?? 'uncertain'
  }
  const label = (r.label || '').toUpperCase()
  if (label === 'NO_FACE') return 'noface'
  if (label === 'UNCERTAIN') return 'uncertain'
  const type = (r.fake_type || r.finalized_reel_fake_type || '').toUpperCase()
  if (r.is_deepfake || label === 'DEEPFAKE') {
    if (type === 'AI_GENERATED') return 'ai'
    if (type === 'BOTH') return 'both'
    if (type === 'FACE_DEEPFAKE') return 'face'
    return 'flagged'
  }
  return 'authentic'
}

export const USER_LABEL_TEXT = { REAL: 'Authentic', AI_GENERATED: 'AI-generated', FACE_DEEPFAKE: 'Face deepfake' }

export function toCsv(rows, columns) {
  const esc = v => {
    const s = v == null ? '' : String(v)
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
  }
  return [columns.map(c => esc(c.header)).join(','), ...rows.map(r => columns.map(c => esc(c.value(r))).join(','))].join('\n')
}

export function download(filename, text, type = 'text/csv') {
  const url = URL.createObjectURL(new Blob([text], { type }))
  const a = Object.assign(document.createElement('a'), { href: url, download: filename })
  a.click()
  URL.revokeObjectURL(url)
}
