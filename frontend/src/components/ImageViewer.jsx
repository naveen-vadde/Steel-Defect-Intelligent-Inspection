import { useState } from 'react'
import { useAuthImage } from '../hooks/useAuthImage'
import { LoadingBlock } from './ui'
import CompareView from './CompareView'

const LABELS = { original: 'Original', enhanced: 'Enhanced', annotated: 'Detected', xai: 'XAI', compare: 'Compare' }

function AuthImg({ url, alt, className = 'base' }) {
  const { src, loading, error } = useAuthImage(url)
  if (loading) return <LoadingBlock height={240} />
  if (error || !src) return <div className="state"><p>Image not available.</p></div>
  return <img className={className} src={src} alt={alt} />
}

function Compare({ a, b, labelA, labelB }) {
  const A = useAuthImage(a), B = useAuthImage(b)
  if (A.loading || B.loading) return <LoadingBlock height={240} />
  if (!A.src || !B.src) return <div className="state"><p>Run enhancement to compare.</p></div>
  return <CompareView srcA={A.src} srcB={B.src} labelA={labelA} labelB={labelB} />
}

/** Tabs: Original / Enhanced / Detected / XAI / Compare. `selected` draws a highlight box on the chosen defect. */
export default function ImageViewer({ images, detections = [], selected, onSelect, width, height, initial = 'annotated' }) {
  const kinds = images.map((i) => i.kind)
  const [view, setView] = useState(kinds.includes(initial) ? initial : kinds[0])
  const urlOf = (k) => images.find((i) => i.kind === k)?.url
  const tabs = ['original', 'enhanced', 'annotated', 'xai'].filter((k) => kinds.includes(k))
  if (kinds.includes('original') && kinds.includes('enhanced')) tabs.push('compare')
  const sel = detections.find((d) => d.id === selected)
  return (
    <div className="viewer">
      <div className="seg" role="tablist" aria-label="Image view">
        {tabs.map((t) => <button key={t} role="tab" aria-selected={view === t} aria-pressed={view === t} onClick={() => setView(t)}>{LABELS[t]}</button>)}
      </div>
      <div className="viewer-stage">
        {view === 'compare'
          ? <Compare a={urlOf('original')} b={urlOf('enhanced')} labelA="Original" labelB="Enhanced" />
          : <>
              <AuthImg url={urlOf(view)} alt={`${LABELS[view]} image`} />
              {sel && width && (
                <svg className="overlay" viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" aria-hidden="true">
                  <rect x={sel.bbox.x1 - 3} y={sel.bbox.y1 - 3} width={sel.bbox.x2 - sel.bbox.x1 + 6} height={sel.bbox.y2 - sel.bbox.y1 + 6} fill="rgba(255,255,255,0.12)" stroke="#fff" strokeWidth="2" strokeDasharray="6 4" />
                </svg>
              )}
              {view === 'xai' && <span className="viewer-tag">Heatmap overlay</span>}
            </>}
      </div>
    </div>
  )
}
