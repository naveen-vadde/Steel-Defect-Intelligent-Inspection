import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, downloadBlob } from '../services/api'
import { useAsync } from '../hooks/useAsync'
import { useToast } from '../context/ToastContext'
import { Card, EmptyState, ErrorState, LoadingBlock, Pagination, SeverityBadge, VerdictBadge } from '../components/ui'
import { fmtDateTime } from '../utils/format'

export default function Reports() {
  const toast = useToast()
  const [q, setQ] = useState('')
  const [term, setTerm] = useState('')
  const [page, setPage] = useState(1)
  const [busy, setBusy] = useState(null)
  useEffect(() => { const t = setTimeout(() => { setTerm(q); setPage(1) }, 300); return () => clearTimeout(t) }, [q])
  const list = useAsync(() => api.listInspections({ status: 'completed', page, page_size: 10, q: term || undefined }), [page, term])
  const get = async (id) => {
    setBusy(id)
    try { downloadBlob(await api.reportBlob(id), `${id}-report.pdf`); toast.success(`${id} report downloaded`) } catch (e) { toast.error(e.message) } finally { setBusy(null) }
  }
  const d = list.data
  return (
    <>
      <div className="page-head"><div><h1>Reports</h1><p>Generate a PDF report for any completed inspection.</p></div></div>
      <Card flush>
        <div className="filters" style={{ gridTemplateColumns: 'minmax(220px, 420px)' }}><div className="field"><label htmlFor="rq">Search</label><input id="rq" className="input" placeholder="Inspection ID, image, batch" value={q} onChange={(e) => setQ(e.target.value)} /></div></div>
        {list.error ? <ErrorState error={list.error} onRetry={list.reload} /> : !d ? <LoadingBlock height={260} /> : !d.items.length ? (
          term ? <EmptyState glyph="⌕" title="No matching results">No completed inspection matches “{term}”.</EmptyState> : <EmptyState title="No reports available" action={<Link className="btn btn-primary" to="/inspection">New inspection</Link>}>Reports are created from completed inspections.</EmptyState>
        ) : (<>
          <div className="table-wrap"><table className="table"><thead><tr><th>Inspection</th><th>Date and time</th><th>Batch</th><th>Defects</th><th>Severity</th><th>Verdict</th><th /></tr></thead>
            <tbody>{d.items.map((r) => <tr key={r.id}><td><Link className="id-link" to={`/inspection/${r.inspection_id}`}>{r.inspection_id}</Link></td><td className="num">{fmtDateTime(r.created_at)}</td><td>{r.batch_code || '-'}</td>
              <td className="num">{r.total_defects}</td><td><SeverityBadge level={r.highest_severity} /></td><td><VerdictBadge verdict={r.verdict} /></td>
              <td><button className="btn btn-sm btn-primary" disabled={busy === r.inspection_id} onClick={() => get(r.inspection_id)}>{busy === r.inspection_id ? 'Generating report...' : 'Download PDF'}</button></td></tr>)}</tbody></table></div>
          <Pagination page={d.page} pages={d.pages} total={d.total} onChange={setPage} />
        </>)}
      </Card>
    </>
  )
}
