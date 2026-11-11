import { sevInfo, pct } from '../utils/format'

export function SeverityBadge({ level }) {
  const s = sevInfo(level)
  return <span className={`badge sev-${level || 'none'}`} title={`Severity: ${s.label}`}><span aria-hidden="true">{s.glyph}</span>{s.label}</span>
}

export function ConfidenceBadge({ value }) {
  if (value == null) return <span className="muted">-</span>
  const cls = value >= 0.8 ? 'badge-ok' : value >= 0.5 ? 'badge-warn' : 'badge-bad'
  return <span className={`badge ${cls} conf`} title="Detection confidence">{pct(value)}</span>
}

export function VerdictBadge({ verdict }) {
  const cls = verdict === 'PASS' ? 'badge-ok' : verdict === 'FAIL' ? 'badge-bad' : verdict === 'REVIEW' ? 'badge-warn' : 'badge-neutral'
  const g = verdict === 'PASS' ? '✓' : verdict === 'FAIL' ? '✕' : verdict === 'REVIEW' ? '!' : '–'
  return <span className={`badge ${cls}`}><span aria-hidden="true">{g}</span>{verdict || '-'}</span>
}

export function StatusBadge({ status }) {
  const cls = status === 'completed' ? 'badge-ok' : status === 'failed' ? 'badge-bad' : 'badge-neutral'
  return <span className={`badge ${cls}`}>{status}</span>
}

export const DataBadge = ({ mode }) => (mode === 'DEMO' ? <span className="badge badge-demo" title="Simulated demo data">DEMO</span> : <span className="badge badge-neutral">{mode}</span>)

export function Spinner({ label }) {
  return <span className="row" role="status"><span className="spinner" />{label && <span className="muted">{label}</span>}</span>
}

export function EmptyState({ glyph = '∅', title, children, action }) {
  return <div className="state"><div className="glyph" aria-hidden="true">{glyph}</div><h3>{title}</h3>{children && <p>{children}</p>}{action}</div>
}

export function ErrorState({ error, onRetry, title = 'Could not load this data' }) {
  return (
    <div className="state error" role="alert">
      <div className="glyph" aria-hidden="true">⚠</div>
      <h3>{title}</h3>
      <p>{error?.message || 'Unexpected error.'}</p>
      {onRetry && <button className="btn btn-sm" onClick={onRetry}>Try again</button>}
    </div>
  )
}

export function LoadingBlock({ height = 160 }) {
  return <div className="skeleton" style={{ height }} aria-busy="true" aria-label="Loading" />
}

export function Modal({ title, children, onClose, actions }) {
  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title} onClick={(e) => e.stopPropagation()}>
        <h3>{title}</h3>
        <div className="muted">{children}</div>
        <div className="actions">{actions}</div>
      </div>
    </div>
  )
}

export function Pagination({ page, pages, total, onChange }) {
  return (
    <div className="pager">
      <span className="muted small">{total} result{total === 1 ? '' : 's'}</span>
      <span className="right row">
        <button className="btn btn-sm" disabled={page <= 1} onClick={() => onChange(page - 1)}>Previous</button>
        <span className="small num">Page {page} of {pages}</span>
        <button className="btn btn-sm" disabled={page >= pages} onClick={() => onChange(page + 1)}>Next</button>
      </span>
    </div>
  )
}

export function ProgressSteps({ steps, current }) {
  return (
    <div className="steps" role="status" aria-live="polite">
      {steps.map((s, i) => (
        <div key={s} className={`step ${i < current ? 'done' : i === current ? 'active' : ''}`}>
          <span className="mark" aria-hidden="true">{i < current ? '✓' : i === current ? '…' : ''}</span>{s}
        </div>
      ))}
    </div>
  )
}

export function Card({ title, actions, children, flush }) {
  return (
    <section className="card">
      {title && <div className="card-head"><h2>{title}</h2>{actions}</div>}
      <div className={`card-body ${flush ? 'flush' : ''}`}>{children}</div>
    </section>
  )
}
