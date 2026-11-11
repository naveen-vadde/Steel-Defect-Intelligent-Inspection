import { SeverityBadge, ConfidenceBadge, EmptyState } from './ui'
import { num } from '../utils/format'

export default function DetectionList({ detections, selected, onSelect }) {
  if (!detections.length) return <EmptyState glyph="✓" title="No defects found">No region exceeded the confidence threshold for this image.</EmptyState>
  return (
    <div className="det-list">
      {detections.map((d, i) => (
        <button key={d.id ?? i} className={`det sev-b-${d.severity}`} aria-pressed={selected === (d.id ?? i)} onClick={() => onSelect?.(selected === (d.id ?? i) ? null : (d.id ?? i))}>
          <span className="row spread"><b>{d.display_name}</b><span className="row"><ConfidenceBadge value={d.confidence} /><SeverityBadge level={d.severity} /></span></span>
          <dl>
            <dt>Location</dt><dd>({Math.round(d.bbox.x1)}, {Math.round(d.bbox.y1)}) to ({Math.round(d.bbox.x2)}, {Math.round(d.bbox.y2)})</dd>
            <dt>Area</dt><dd>{num(Math.round(d.area))} px ({(d.area_ratio * 100).toFixed(2)}% of image)</dd>
          </dl>
        </button>
      ))}
    </div>
  )
}
