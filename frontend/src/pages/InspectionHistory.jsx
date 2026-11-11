import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, downloadBlob } from '../services/api'
import { useAsync } from '../hooks/useAsync'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { Card, EmptyState, ErrorState, LoadingBlock, Modal, Pagination, SeverityBadge, ConfidenceBadge, VerdictBadge, StatusBadge, DataBadge } from '../components/ui'
import Thumb from '../components/Thumb'
import { fmtDateTime } from '../utils/format'

const EMPTY = { q: '', defect: '', severity: '', min_confidence: '', status: '', batch: '', operator: '', date_from: '', date_to: '', sort: 'newest' }

export default function InspectionHistory() {
  const { user } = useAuth()
  const toast = useToast()
  const nav = useNavigate()
  const [f, setF] = useState(EMPTY)
  const [q, setQ] = useState('')
  const [page, setPage] = useState(1)
  const [toDelete, setToDelete] = useState(null)
  const [busyId, setBusyId] = useState(null)
  const opts = useAsync(api.filterOptions, [])

  useEffect(() => { const t = setTimeout(() => { setF((p) => ({ ...p, q })); setPage(1) }, 300); return () => clearTimeout(t) }, [q])
  const params = Object.fromEntries(Object.entries({ ...f, page, page_size: 10 }).filter(([, v]) => v !== ''))
  if (params.date_to) params.date_to = new Date(new Date(params.date_to).getTime() + 86400000).toISOString().slice(0, 10)
  const list = useAsync(() => api.listInspections(params), [JSON.stringify(params)])
  const set = (k, v) => { setF((p) => ({ ...p, [k]: v })); setPage(1) }
  const filtered = JSON.stringify({ ...f, q: '' }) !== JSON.stringify({ ...EMPTY }) || q

  const download = async (id) => {
    setBusyId(id)
    try { downloadBlob(await api.reportBlob(id), `${id}-report.pdf`); toast.success('Report downloaded') } catch (e) { toast.error(e.message) } finally { setBusyId(null) }
  }
  const del = async () => {
    try { await api.deleteInspection(toDelete); toast.success(`${toDelete} deleted`); setToDelete(null); list.reload() } catch (e) { toast.error(e.message); setToDelete(null) }
  }
  const d = list.data
  const o = opts.data
  return (
    <>
      <div className="page-head"><div><h1>Inspection history</h1><p>Search and filter every recorded inspection.</p></div></div>
      <Card flush>
        <div className="filters">
          <div className="field"><label htmlFor="hq">Search</label><input id="hq" className="input" placeholder="ID, image, batch, operator" value={q} onChange={(e) => setQ(e.target.value)} /></div>
          <div className="field"><label htmlFor="hd">Defect</label><select id="hd" className="select" value={f.defect} onChange={(e) => set('defect', e.target.value)}><option value="">All</option>{o?.defects.map((x) => <option key={x.name} value={x.name}>{x.display}</option>)}</select></div>
          <div className="field"><label htmlFor="hs">Severity</label><select id="hs" className="select" value={f.severity} onChange={(e) => set('severity', e.target.value)}><option value="">All</option>{o?.severities.map((x) => <option key={x} value={x}>{x[0].toUpperCase() + x.slice(1)}</option>)}</select></div>
          <div className="field"><label htmlFor="hc">Min. confidence</label><select id="hc" className="select" value={f.min_confidence} onChange={(e) => set('min_confidence', e.target.value)}><option value="">Any</option>{[0.5, 0.6, 0.7, 0.8, 0.9].map((v) => <option key={v} value={v}>{'≥ ' + Math.round(v * 100) + '%'}</option>)}</select></div>
          <div className="field"><label htmlFor="hst">Status</label><select id="hst" className="select" value={f.status} onChange={(e) => set('status', e.target.value)}><option value="">All</option><option value="completed">Completed</option><option value="pending">Pending</option><option value="failed">Failed</option></select></div>
          <div className="field"><label htmlFor="hb">Batch</label><select id="hb" className="select" value={f.batch} onChange={(e) => set('batch', e.target.value)}><option value="">All</option>{o?.batches.map((x) => <option key={x}>{x}</option>)}</select></div>
          <div className="field"><label htmlFor="ho">Operator</label><select id="ho" className="select" value={f.operator} onChange={(e) => set('operator', e.target.value)}><option value="">All</option>{o?.operators.map((x) => <option key={x}>{x}</option>)}</select></div>
          <div className="field"><label htmlFor="hf">From</label><input id="hf" className="input" type="date" value={f.date_from} onChange={(e) => set('date_from', e.target.value)} /></div>
          <div className="field"><label htmlFor="ht">To</label><input id="ht" className="input" type="date" value={f.date_to} onChange={(e) => set('date_to', e.target.value)} /></div>
          <div className="field"><label htmlFor="hso">Sort</label><select id="hso" className="select" value={f.sort} onChange={(e) => set('sort', e.target.value)}><option value="newest">Newest</option><option value="oldest">Oldest</option><option value="defects">Most defects</option><option value="confidence">Highest confidence</option></select></div>
          <div className="field"><label>&nbsp;</label><button className="btn" onClick={() => { setF(EMPTY); setQ(''); setPage(1) }} disabled={!filtered}>Clear filters</button></div>
        </div>
        {list.error ? <ErrorState error={list.error} onRetry={list.reload} /> : !d ? <LoadingBlock height={300} /> : !d.items.length ? (
          filtered ? <EmptyState glyph="⌕" title="No matching results">Try removing a filter or widening the date range.</EmptyState>
            : <EmptyState title="No inspections yet" action={<Link className="btn btn-primary" to="/inspection">New inspection</Link>}>Completed inspections appear here.</EmptyState>
        ) : (
          <>
            <div className="table-wrap"><table className="table">
              <thead><tr><th>Inspection</th><th>Date and time</th><th>Image</th><th>Batch</th><th>Operator</th><th>Defects</th><th>Severity</th><th>Confidence</th><th>Verdict</th><th>Status</th><th>Actions</th></tr></thead>
              <tbody>{d.items.map((r) => (
                <tr key={r.id}>
                  <td><Link className="id-link" to={`/inspection/${r.inspection_id}`}>{r.inspection_id}</Link> <DataBadge mode={r.mode} /></td>
                  <td className="num">{fmtDateTime(r.created_at)}</td>
                  <td><Thumb code={r.inspection_id} /></td>
                  <td>{r.batch_code || '-'}</td><td>{r.operator || '-'}</td>
                  <td className="num">{r.total_defects}<div className="small muted">{r.defect_classes.join(', ')}</div></td>
                  <td><SeverityBadge level={r.highest_severity} /></td>
                  <td>{r.total_defects ? <ConfidenceBadge value={r.average_confidence} /> : '-'}</td>
                  <td><VerdictBadge verdict={r.verdict} /></td><td><StatusBadge status={r.status} /></td>
                  <td><span className="row">
                    <button className="btn btn-sm" onClick={() => nav(`/inspection/${r.inspection_id}`)}>View</button>
                    <button className="btn btn-sm" disabled={r.status !== 'completed' || busyId === r.inspection_id} onClick={() => download(r.inspection_id)}>{busyId === r.inspection_id ? 'Generating report...' : 'Report'}</button>
                    {user?.role === 'admin' && <button className="btn btn-sm btn-danger" onClick={() => setToDelete(r.inspection_id)}>Delete</button>}
                  </span></td>
                </tr>))}</tbody>
            </table></div>
            <Pagination page={d.page} pages={d.pages} total={d.total} onChange={setPage} />
          </>)}
      </Card>
      {toDelete && <Modal title={`Delete ${toDelete}?`} onClose={() => setToDelete(null)} actions={<><button className="btn" onClick={() => setToDelete(null)}>Cancel</button><button className="btn btn-danger" onClick={del}>Delete inspection</button></>}>This permanently removes the inspection, its detections and stored images.</Modal>}
    </>
  )
}
