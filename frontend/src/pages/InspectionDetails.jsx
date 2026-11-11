import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, downloadBlob } from '../services/api'
import { useAsync } from '../hooks/useAsync'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { Card, ConfidenceBadge, DataBadge, ErrorState, LoadingBlock, Modal, SeverityBadge, StatusBadge, VerdictBadge } from '../components/ui'
import ImageViewer from '../components/ImageViewer'
import DetectionList from '../components/DetectionList'
import { fmtDateTime, ms, num, pct } from '../utils/format'

export default function InspectionDetails() {
  const { id } = useParams()
  const nav = useNavigate()
  const { user } = useAuth()
  const toast = useToast()
  const { data: d, error, loading, reload } = useAsync(() => api.getInspection(id), [id])
  const [sel, setSel] = useState(null)
  const [busy, setBusy] = useState(false)
  const [confirm, setConfirm] = useState(false)

  if (error) return <ErrorState error={error} onRetry={reload} title={error.status === 404 ? 'Inspection not found' : undefined} />
  if (loading || !d) return <LoadingBlock height={420} />

  const report = async () => {
    setBusy(true)
    try { downloadBlob(await api.reportBlob(d.inspection_id), `${d.inspection_id}-report.pdf`); toast.success('Report downloaded') } catch (e) { toast.error(e.message) } finally { setBusy(false) }
  }
  const del = async () => { try { await api.deleteInspection(d.inspection_id); toast.success('Inspection deleted'); nav('/inspection-history') } catch (e) { toast.error(e.message); setConfirm(false) } }
  const s = d.summary
  return (
    <>
      <div className="page-head">
        <div><p><Link to="/inspection-history">← History</Link></p><h1>{d.inspection_id}</h1>
          <p className="row wrap"><StatusBadge status={d.status} /><VerdictBadge verdict={s.verdict} /><DataBadge mode={d.mode} /><span className="muted num">{fmtDateTime(d.created_at)}</span></p></div>
        <span className="row">
          <button className="btn btn-primary" disabled={busy || d.status !== 'completed'} onClick={report}>{busy ? 'Generating report...' : 'Generate and download PDF'}</button>
          {user?.role === 'admin' && <button className="btn btn-danger" onClick={() => setConfirm(true)}>Delete</button>}
        </span>
      </div>
      {d.status === 'failed' && <div className="notice error" role="alert">This inspection failed: {d.error_message}</div>}
      {d.status === 'pending' && <div className="notice warn">This inspection has not been run yet.</div>}
      <div className="grid-3-2">
        <Card title="Images"><ImageViewer images={d.images} detections={d.detections} selected={sel} width={d.width} height={d.height} /></Card>
        <Card title={`Detected defects (${d.detections.length})`}><DetectionList detections={d.detections} selected={sel} onSelect={setSel} /></Card>
      </div>
      <div className="grid-2">
        <Card title="Statistics">
          <div className="det" style={{ border: 0, padding: 0, cursor: 'default' }}><dl>
            <dt>Total defects</dt><dd>{s.total_defects}</dd><dt>Highest severity</dt><dd><SeverityBadge level={s.highest_severity} /></dd>
            <dt>Average confidence</dt><dd>{d.detections.length ? <ConfidenceBadge value={s.average_confidence} /> : '-'}</dd>
            <dt>Quality status</dt><dd>{s.quality_status}</dd><dt>Processing time</dt><dd>{ms(d.processing_ms)}</dd>
            <dt>Image size</dt><dd>{d.width} × {d.height} px</dd><dt>Severity method</dt><dd>{d.severity_method}</dd>
          </dl></div>
        </Card>
        <Card title="Model and context">
          <div className="det" style={{ border: 0, padding: 0, cursor: 'default' }}><dl>
            <dt>Model</dt><dd>{d.model} {d.model_version}</dd><dt>Detection mode</dt><dd>{d.mode}</dd><dt>Threshold</dt><dd>{d.confidence_threshold}</dd>
            <dt>Operator</dt><dd>{d.operator || '-'}</dd><dt>Batch</dt><dd>{d.batch_code || '-'}</dd><dt>Production line</dt><dd>{d.production_line || '-'}</dd>
            <dt>Image file</dt><dd>{d.image_name}</dd><dt>Enhancement</dt><dd>{d.enhancement_ops.length ? d.enhancement_ops.join(', ') : 'None'}</dd>
          </dl></div>
        </Card>
      </div>
      <Card title="Explainability">
        <div className={`notice ${d.xai.explanation_type.startsWith('DEMO') ? 'demo' : ''}`}><span><b>Explanation type: {d.xai.explanation_type}.</b> {d.xai.explanation || 'Not available.'}</span></div>
        {!d.xai.heatmap_available && d.status === 'completed' && <p className="muted small" style={{ marginTop: 8 }}>No heatmap for this inspection.</p>}
      </Card>
      {d.detections.length > 0 && (
        <Card title="Defect table" flush><div className="table-wrap"><table className="table">
          <thead><tr><th>Defect</th><th>Confidence</th><th>X1</th><th>Y1</th><th>X2</th><th>Y2</th><th>Area (px)</th><th>Severity</th><th>Why this severity</th></tr></thead>
          <tbody>{d.detections.map((x) => <tr key={x.id} className={sel === x.id ? 'selected' : ''} onClick={() => setSel(x.id)}><td>{x.display_name}</td><td><ConfidenceBadge value={x.confidence} /></td>
            <td className="num">{Math.round(x.bbox.x1)}</td><td className="num">{Math.round(x.bbox.y1)}</td><td className="num">{Math.round(x.bbox.x2)}</td><td className="num">{Math.round(x.bbox.y2)}</td>
            <td className="num">{num(Math.round(x.area))}</td><td><SeverityBadge level={x.severity} /></td><td className="small muted">{x.severity_reason}</td></tr>)}</tbody>
        </table></div></Card>)}
      {confirm && <Modal title={`Delete ${d.inspection_id}?`} onClose={() => setConfirm(false)} actions={<><button className="btn" onClick={() => setConfirm(false)}>Cancel</button><button className="btn btn-danger" onClick={del}>Delete inspection</button></>}>This cannot be undone.</Modal>}
    </>
  )
}
