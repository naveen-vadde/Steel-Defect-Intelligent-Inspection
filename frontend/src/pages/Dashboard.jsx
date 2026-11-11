import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import { useAsync } from '../hooks/useAsync'
import { useConfig } from '../context/ConfigContext'
import { Card, ErrorState, LoadingBlock, SeverityBadge, ConfidenceBadge, VerdictBadge, EmptyState, DataBadge } from '../components/ui'
import { HBars, SeverityBars, TrendChart } from '../components/Charts'
import Thumb from '../components/Thumb'
import { fmtDateTime, ms, pct, num } from '../utils/format'

const QCLASS = { Excellent: 'badge-ok', Good: 'badge-ok', Warning: 'badge-warn', Critical: 'badge-bad', 'No data': 'badge-neutral' }

export default function Dashboard() {
  const { config } = useConfig()
  const [period, setPeriod] = useState('daily')
  const sum = useAsync(api.summary, [])
  const defects = useAsync(api.defects, [])
  const sev = useAsync(api.severity, [])
  const trend = useAsync(() => api.trends(period), [period])
  const recent = useAsync(() => api.recent(8), [])
  const s = sum.data
  return (
    <>
      <div className="page-head">
        <div><h1>Dashboard</h1><p>Plant-wide inspection status.</p></div>
        {s && <span className="row"><DataBadge mode={s.data_source} />{s.is_demo && <span className="muted small">{s.note}</span>}</span>}
        <Link className="btn btn-primary" to="/inspection">New inspection</Link>
      </div>

      {sum.error ? <ErrorState error={sum.error} onRetry={sum.reload} /> : !s ? <LoadingBlock height={74} /> : (
        <div className="status-strip" aria-label="Status overview">
          <div><span className="t">System status</span><span className="s"><span className="dot ok" />Online</span></div>
          <div><span className="t">Inspection status</span><span className="s"><span className={`dot ${s.total_inspections ? 'ok' : 'warn'}`} />{s.total_inspections ? `${s.total_inspections} completed` : 'No inspections yet'}</span></div>
          <div><span className="t">Defect status</span><span className="s"><span className={`dot ${s.critical_defects ? 'bad' : s.defects_detected ? 'warn' : 'ok'}`} />{s.critical_defects ? `${s.critical_defects} critical` : s.defects_detected ? `${s.defects_detected} defects logged` : 'No defects'}</span></div>
          <div><span className="t">Quality status ({s.quality.method.startsWith('Demo') ? 'demo' : 'calc'})</span><span className="s"><span className={`badge ${QCLASS[s.quality.label]}`}>{s.quality.label}</span>{s.quality.score != null && <span className="muted small num">{s.quality.score}/100</span>}</span></div>
        </div>
      )}

      {s && (
        <div className="kpis">
          {[['Total inspections', num(s.total_inspections), ''], ['Defects detected', num(s.defects_detected), 'k-warn'], ['Defect-free', num(s.defect_free), 'k-ok'],
            ['Critical defects', num(s.critical_defects), s.critical_defects ? 'k-bad' : 'k-ok'], ['Average confidence', pct(s.average_confidence, 1), ''], ['Avg inspection time', ms(s.average_inspection_ms), '']]
            .map(([k, v, c]) => <div key={k} className={`card kpi ${c}`}><span className="k">{k}</span><span className="v">{v}</span></div>)}
        </div>
      )}

      <div className="grid-3-2">
        <Card title="Inspection trend" actions={<div className="seg" role="group" aria-label="Trend period">{['daily', 'weekly', 'monthly'].map((p) => <button key={p} aria-pressed={period === p} onClick={() => setPeriod(p)}>{p[0].toUpperCase() + p.slice(1)}</button>)}</div>}>
          {trend.error ? <ErrorState error={trend.error} onRetry={trend.reload} /> : !trend.data ? <LoadingBlock /> : trend.data.points.every((p) => !p.inspections) ? <EmptyState title="No inspections in this period" /> : <TrendChart points={trend.data.points} />}
        </Card>
        <div className="stack">
          <Card title="Severity distribution">{sev.error ? <ErrorState error={sev.error} onRetry={sev.reload} /> : !sev.data ? <LoadingBlock height={110} /> : <SeverityBars items={sev.data.items} />}</Card>
        </div>
      </div>

      <Card title="Defect distribution">
        {defects.error ? <ErrorState error={defects.error} onRetry={defects.reload} /> : !defects.data ? <LoadingBlock height={140} /> :
          <HBars items={defects.data.items.map((i) => ({ key: i.class_name, label: i.display, value: i.count }))} />}
      </Card>

      <Card title="Recent inspections" flush actions={<Link to="/inspection-history" className="btn btn-sm">View all</Link>}>
        {recent.error ? <ErrorState error={recent.error} onRetry={recent.reload} /> : !recent.data ? <LoadingBlock /> : !recent.data.length ?
          <EmptyState title="No inspections yet" action={<Link className="btn btn-primary" to="/inspection">Run your first inspection</Link>}>Upload a steel surface image to start.</EmptyState> : (
          <div className="table-wrap"><table className="table">
            <thead><tr><th>Inspection</th><th>Date and time</th><th>Image</th><th>Defects</th><th>Highest severity</th><th>Confidence</th><th>Status</th></tr></thead>
            <tbody>{recent.data.map((r) => (
              <tr key={r.id}>
                <td><Link className="id-link" to={`/inspection/${r.inspection_id}`}>{r.inspection_id}</Link></td>
                <td className="num">{fmtDateTime(r.created_at)}</td>
                <td><Thumb code={r.inspection_id} /></td>
                <td className="num">{r.total_defects}</td>
                <td><SeverityBadge level={r.highest_severity} /></td>
                <td>{r.total_defects ? <ConfidenceBadge value={r.average_confidence} /> : <span className="muted">-</span>}</td>
                <td><VerdictBadge verdict={r.verdict} /></td>
              </tr>))}</tbody>
          </table></div>)}
      </Card>
      {config?.detection_mode === 'mock' && <p className="muted small">Quality score, distributions and trends are demo calculations from simulated detections.</p>}
    </>
  )
}
