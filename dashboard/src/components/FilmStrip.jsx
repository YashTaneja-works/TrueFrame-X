// FilmStrip.jsx — the last N checks as a strip of frames. One tab stop; arrow keys move along it.

import { useEffect, useRef, useState } from 'react'
import { ago, ms, pct, verdictOf } from '../lib/format'
import { Verdict } from './ui'

export default function FilmStrip({ records }) {
  const [active, setActive] = useState(records.length - 1)
  const refs = useRef([])
  const scroller = useRef(null)

  // Keep the newest frame in view on first paint.
  useEffect(() => {
    if (scroller.current) scroller.current.scrollLeft = scroller.current.scrollWidth
  }, [])

  const idx = Math.min(active, records.length - 1)
  const move = (to, e) => {
    e.preventDefault()
    const next = Math.max(0, Math.min(records.length - 1, to))
    setActive(next)
    refs.current[next]?.focus()
  }
  const onKey = (e, i) => {
    if (e.key === 'ArrowRight') move(i + 1, e)
    else if (e.key === 'ArrowLeft') move(i - 1, e)
    else if (e.key === 'Home') move(0, e)
    else if (e.key === 'End') move(records.length - 1, e)
  }

  const r = records[idx]
  return (
    <div className="strip-wrap">
      <div className="strip-holes" aria-hidden="true" />
      <div className="strip" ref={scroller} role="listbox" aria-label="Latest checks, oldest to newest" aria-orientation="horizontal">
        {records.map((rec, i) => {
          const v = verdictOf(rec)
          const height = Math.max(8, Math.round((rec.confidence ?? 0) * 100))
          return (
            <button
              key={rec.id}
              ref={el => (refs.current[i] = el)}
              type="button"
              role="option"
              className="frame"
              data-v={v}
              aria-selected={i === idx}
              tabIndex={i === idx ? 0 : -1}
              onClick={() => setActive(i)}
              onFocus={() => setActive(i)}
              onKeyDown={e => onKey(e, i)}
              aria-label={`Check ${rec.id}, ${v}, fake score ${pct(rec.confidence)}`}
            >
              <i style={{ height: `${height}%` }} />
            </button>
          )
        })}
      </div>
      <div className="strip-holes" aria-hidden="true" />
      <div className="strip-caption" aria-live="polite">
        <Verdict of={verdictOf(r)} />
        <span>Fake score {pct(r.confidence)}</span>
        <span>{r.source_app || 'Unknown source'}</span>
        <span>{ms(r.inference_time_ms)}</span>
        <span>{ago(r.created_at)}</span>
        <a href="#/detections" style={{ marginLeft: 'auto', color: '#cfe0ff' }}>See all detections</a>
      </div>
    </div>
  )
}
