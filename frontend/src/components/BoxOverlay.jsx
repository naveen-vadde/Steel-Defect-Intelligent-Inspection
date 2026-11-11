const COLORS = { low: '#34c759', medium: '#f5b50b', high: '#ff7a1a', critical: '#ff4d4d' }

/** SVG boxes scaled to the underlying media via viewBox. */
export default function BoxOverlay({ width, height, detections }) {
  if (!width) return null
  return (
    <svg className="overlay" viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" aria-hidden="true">
      {detections.map((d, i) => {
        const c = COLORS[d.severity] || '#fff'
        const lw = Math.max(width / 220, 2)
        const label = `${d.display_name} ${(d.confidence * 100).toFixed(0)}% ${d.severity.toUpperCase()}`
        const fs = Math.max(width / 40, 11)
        return (
          <g key={i}>
            <rect x={d.x1} y={d.y1} width={d.x2 - d.x1} height={d.y2 - d.y1} fill="none" stroke={c} strokeWidth={lw} />
            <rect x={d.x1} y={Math.max(d.y1 - fs * 1.5, 0)} width={label.length * fs * 0.56 + 8} height={fs * 1.5} fill={c} />
            <text x={d.x1 + 4} y={Math.max(d.y1 - fs * 0.4, fs * 1.05)} fontSize={fs} fontWeight="700" fill="#101820" style={{ fill: '#101820' }}>{label}</text>
          </g>
        )
      })}
    </svg>
  )
}
