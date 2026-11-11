import { sevInfo } from '../utils/format'

export function HBars({ items, max, kind }) {
  const m = max ?? Math.max(1, ...items.map((i) => i.value))
  return (
    <div className="bars" role="list">
      {items.map((i) => (
        <div className="bar-row" key={i.key} role="listitem">
          <span>{i.label}</span>
          <div className="bar-track" aria-hidden="true"><div className={`bar-fill ${kind === 'sev' ? `sev-fill-${i.key}` : ''}`} style={{ width: `${(i.value / m) * 100}%` }} /></div>
          <b className="num">{i.value}</b>
        </div>
      ))}
    </div>
  )
}

export function SeverityBars({ items }) {
  return <HBars kind="sev" items={items.map((i) => ({ key: i.severity, label: `${sevInfo(i.severity).glyph} ${sevInfo(i.severity).label}`, value: i.count }))} />
}

/** Two-series trend: inspections (bars) + defects (line). Pure SVG. */
export function TrendChart({ points }) {
  const W = 640, H = 220, L = 34, B = 28, T = 10, R = 8
  const maxV = Math.max(1, ...points.map((p) => Math.max(p.inspections, p.defects)))
  const nice = Math.ceil(maxV / 4) * 4 || 4
  const iw = (W - L - R) / points.length
  const y = (v) => T + (H - T - B) * (1 - v / nice)
  const line = points.map((p, i) => `${L + iw * i + iw / 2},${y(p.defects)}`).join(' ')
  const every = Math.ceil(points.length / 7)
  return (
    <div>
      <svg className="chart-svg" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Inspection trend: inspections as bars, defects as a line">
        {[0, 1, 2, 3, 4].map((t) => <g key={t}><line className="grid" x1={L} x2={W - R} y1={y((nice / 4) * t)} y2={y((nice / 4) * t)} /><text x={L - 6} y={y((nice / 4) * t) + 4} textAnchor="end">{(nice / 4) * t}</text></g>)}
        {points.map((p, i) => <rect key={i} x={L + iw * i + iw * 0.18} width={iw * 0.64} y={y(p.inspections)} height={H - B - y(p.inspections)} fill="var(--accent)" opacity="0.85" rx="2"><title>{`${p.label}: ${p.inspections} inspections, ${p.defects} defects`}</title></rect>)}
        <polyline points={line} fill="none" stroke="var(--sev-high)" strokeWidth="2.2" />
        {points.map((p, i) => <circle key={i} cx={L + iw * i + iw / 2} cy={y(p.defects)} r="3" fill="var(--sev-high)" />)}
        {points.map((p, i) => i % every === 0 && <text key={i} x={L + iw * i + iw / 2} y={H - 8} textAnchor="middle">{p.label}</text>)}
      </svg>
      <div className="legend"><span><i style={{ background: 'var(--accent)' }} />Inspections</span><span><i style={{ background: 'var(--sev-high)' }} />Defects found</span></div>
    </div>
  )
}

export function StackedBars({ rows }) {
  const sev = ['low', 'medium', 'high', 'critical']
  const max = Math.max(1, ...rows.map((r) => sev.reduce((a, s) => a + r[s], 0)))
  return (
    <div>
      <div className="bars">
        {rows.map((r) => {
          const total = sev.reduce((a, s) => a + r[s], 0)
          return (
            <div className="bar-row" key={r.class_name}>
              <span>{r.display}</span>
              <div className="bar-track" style={{ display: 'flex' }} aria-label={`${total} defects`}>
                {sev.map((s) => r[s] > 0 && <div key={s} className={`bar-fill sev-fill-${s}`} style={{ width: `${(r[s] / max) * 100}%`, borderRadius: 0 }} title={`${sevInfo(s).label}: ${r[s]}`} />)}
              </div>
              <b className="num">{total}</b>
            </div>
          )
        })}
      </div>
      <div className="legend" style={{ marginTop: 12 }}>{sev.map((s) => <span key={s}><i className={`sev-fill-${s}`} />{sevInfo(s).glyph} {sevInfo(s).label}</span>)}</div>
    </div>
  )
}
