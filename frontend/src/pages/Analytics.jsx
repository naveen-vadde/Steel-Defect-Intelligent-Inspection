import { useState } from 'react'
import { api } from '../services/api'
import { useAsync } from '../hooks/useAsync'
import { Card, DataBadge, EmptyState, ErrorState, LoadingBlock } from '../components/ui'
import { StackedBars, TrendChart } from '../components/Charts'

export default function Analytics() {
  const [period, setPeriod] = useState('weekly')
  const a = useAsync(api.analytics, [])
  const t = useAsync(() => api.trends(period), [period])
  return (
    <>
      <div className="page-head"><div><h1>Analytics</h1><p>Where defects come from and how they are graded.</p></div>{a.data && <DataBadge mode={a.data.data_source} />}</div>
      <Card title="Trend" actions={<div className="seg" role="group" aria-label="Period">{['daily', 'weekly', 'monthly'].map((p) => <button key={p} aria-pressed={period === p} onClick={() => setPeriod(p)}>{p[0].toUpperCase() + p.slice(1)}</button>)}</div>}>
        {t.error ? <ErrorState error={t.error} onRetry={t.reload} /> : !t.data ? <LoadingBlock /> : <TrendChart points={t.data.points} />}
      </Card>
      {a.error ? <ErrorState error={a.error} onRetry={a.reload} /> : !a.data ? <LoadingBlock height={240} /> : (
        <div className="grid-2">
          <Card title="Defect class by severity"><StackedBars rows={a.data.class_severity} /></Card>
          <Card title="Batches" flush>{!a.data.batches.length ? <EmptyState title="No batches yet" /> : (
            <div className="table-wrap"><table className="table"><thead><tr><th>Batch</th><th>Inspections</th><th>Defects</th><th>Defects / inspection</th></tr></thead>
              <tbody>{a.data.batches.map((b) => <tr key={b.batch}><td>{b.batch}</td><td className="num">{b.inspections}</td><td className="num">{b.defects}</td><td className="num">{b.defects_per_inspection}</td></tr>)}</tbody></table></div>)}</Card>
          <Card title="Operators" flush><div className="table-wrap"><table className="table"><thead><tr><th>Operator</th><th>Inspections</th></tr></thead>
            <tbody>{a.data.operators.map((o) => <tr key={o.operator}><td>{o.operator}</td><td className="num">{o.inspections}</td></tr>)}</tbody></table></div></Card>
        </div>)}
      {a.data?.is_demo && <p className="muted small">{a.data.note}</p>}
    </>
  )
}
