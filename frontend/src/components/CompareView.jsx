import { useState } from 'react'

/** Before/after slider for two image sources (blob/data/object URLs). */
export default function CompareView({ srcA, srcB, labelA = 'Original', labelB = 'Enhanced' }) {
  const [pos, setPos] = useState(50)
  return (
    <div className="compare">
      <img src={srcB} alt={labelB} />
      <div className="top" style={{ clipPath: `inset(0 ${100 - pos}% 0 0)` }}><img src={srcA} alt={labelA} /></div>
      <div className="handle" style={{ left: `${pos}%` }} />
      <input className="compare-range" type="range" min="0" max="100" value={pos} onChange={(e) => setPos(+e.target.value)} aria-label={`Slider between ${labelA} and ${labelB}`} />
      <span className="viewer-tag">{labelA}</span>
      <span className="viewer-tag" style={{ left: 'auto', right: 8 }}>{labelB}</span>
    </div>
  )
}
