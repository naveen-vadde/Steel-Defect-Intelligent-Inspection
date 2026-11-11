export const SEVERITY = {
  none: { label: 'None', glyph: '○', rank: 0 },
  low: { label: 'Low', glyph: '●', rank: 1 },
  medium: { label: 'Medium', glyph: '▲', rank: 2 },
  high: { label: 'High', glyph: '◆', rank: 3 },
  critical: { label: 'Critical', glyph: '■', rank: 4 },
}
export const sevInfo = (s) => SEVERITY[s] || SEVERITY.none

export const pct = (v, d = 0) => (v == null ? '-' : `${(v * 100).toFixed(d)}%`)
export const num = (v) => (v == null ? '-' : Number(v).toLocaleString())
export const ms = (v) => (v == null ? '-' : v >= 1000 ? `${(v / 1000).toFixed(2)} s` : `${Math.round(v)} ms`)

const toDate = (iso) => new Date(iso.endsWith('Z') ? iso : iso + 'Z')
export function fmtDate(iso) {
  if (!iso) return '-'
  return toDate(iso).toLocaleDateString(undefined, { day: '2-digit', month: 'short', year: 'numeric' })
}
export function fmtTime(iso) {
  if (!iso) return ''
  return toDate(iso).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })
}
export const fmtDateTime = (iso) => `${fmtDate(iso)} ${fmtTime(iso)}`

export const defectName = (cfg, name) => cfg?.classes?.find((c) => c.name === name)?.display || name
