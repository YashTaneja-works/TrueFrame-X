// useColors.js — resolved theme colours for chart libraries (SVG attributes can't reliably use var()).
import { useEffect, useState } from 'react'

const NAMES = ['authentic', 'ai', 'face', 'both', 'neutral']

function read() {
  const css = getComputedStyle(document.documentElement)
  const get = n => css.getPropertyValue(n).trim()
  return {
    ...Object.fromEntries(NAMES.map(n => [n, get(`--v-${n}`)])),
    ink: get('--ink'), ink2: get('--ink-2'), ink3: get('--ink-3'), rule: get('--rule'), panel: get('--panel'), accent: get('--accent'),
  }
}

export default function useColors() {
  const [colors, setColors] = useState(read)
  useEffect(() => {
    const obs = new MutationObserver(() => setColors(read()))
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] })
    return () => obs.disconnect()
  }, [])
  return colors
}
