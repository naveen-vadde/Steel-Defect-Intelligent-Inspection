import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../services/api'
import { useConfig } from '../context/ConfigContext'
import { useToast } from '../context/ToastContext'
import { Card, DataBadge, EmptyState, SeverityBadge, ConfidenceBadge, Spinner } from '../components/ui'
import BoxOverlay from '../components/BoxOverlay'
import { pct } from '../utils/format'

const CAM_ERRORS = {
  NotAllowedError: 'Camera permission was denied. Allow camera access in the browser, or upload an image below.',
  NotFoundError: 'No camera detected on this device. Upload an image below instead.',
  NotReadableError: 'The camera is in use by another application.',
}

export default function LiveInspection() {
  const { config } = useConfig()
  const toast = useToast()
  const video = useRef(null)
  const canvas = useRef(document.createElement('canvas'))
  const stream = useRef(null)
  const inflight = useRef(false)
  const [status, setStatus] = useState('idle') // idle | starting | live | error
  const [camError, setCamError] = useState('')
  const [auto, setAuto] = useState(false)
  const [snap, setSnap] = useState(null) // {url, blob}
  const [res, setRes] = useState(null)
  const [stats, setStats] = useState({ fps: 0, inspection_count: 0, defect_count: 0 })
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [fileUrl, setFileUrl] = useState(null)
  const threshold = Number(localStorage.getItem('sdi_threshold')) || config?.confidence_threshold || 0.25
  const hasCam = !!navigator.mediaDevices?.getUserMedia

  const stop = useCallback(() => {
    stream.current?.getTracks().forEach((t) => t.stop()); stream.current = null
    if (video.current) video.current.srcObject = null
    setStatus('idle'); setAuto(false)
  }, [])
  useEffect(() => stop, [stop])

  const start = async () => {
    if (!hasCam) { setStatus('error'); setCamError('This browser does not support camera access (or the page is not served over HTTPS/localhost). Upload an image below.'); return }
    setStatus('starting'); setCamError(''); setSnap(null); setRes(null)
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false })
      video.current.srcObject = stream.current
      await video.current.play()
      api.cameraReset().catch(() => {})
      setStats({ fps: 0, inspection_count: 0, defect_count: 0 }); setStatus('live')
    } catch (e) { setStatus('error'); setCamError(CAM_ERRORS[e.name] || 'The camera could not be started.') }
  }

  const grab = () => new Promise((resolve) => {
    const v = video.current
    const scale = Math.min(1, 800 / v.videoWidth)
    canvas.current.width = Math.round(v.videoWidth * scale); canvas.current.height = Math.round(v.videoHeight * scale)
    canvas.current.getContext('2d').drawImage(v, 0, 0, canvas.current.width, canvas.current.height)
    canvas.current.toBlob((b) => resolve(b), 'image/jpeg', 0.85)
  })

  const inspect = useCallback(async (blob, save = false) => {
    if (inflight.current) return
    inflight.current = true; setBusy(true); setErr('')
    try {
      const r = await api.cameraInspect(blob, threshold, save)
      setRes(r); setStats(r.stats)
      if (r.saved_inspection) toast.success(`Saved as ${r.saved_inspection}`)
    } catch (e) { setErr(e.message); setAuto(false) } finally { inflight.current = false; setBusy(false) }
  }, [threshold, toast])

  useEffect(() => {
    if (!auto || status !== 'live') return undefined
    const t = setInterval(async () => { if (video.current?.videoWidth) inspect(await grab()) }, 1200)
    return () => clearInterval(t)
  }, [auto, status, inspect])

  const capture = async () => { const b = await grab(); setSnap({ blob: b, url: URL.createObjectURL(b) }); setAuto(false) }
  const clearSnap = () => { if (snap) URL.revokeObjectURL(snap.url); setSnap(null); setRes(null) }

  const onFile = async (f) => {
    if (!f) return
    if (!/\.(jpe?g|png)$/i.test(f.name)) { setErr('Choose a .jpg, .jpeg or .png image.'); return }
    setErr(''); setFileUrl(URL.createObjectURL(f)); setBusy(true)
    try { const r = await api.predict(f, threshold); setRes({ ...r, stats }) } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }

  const top = res?.detections?.length ? [...res.detections].sort((a, b) => b.confidence - a.confidence)[0] : null
  const showSnap = snap || fileUrl
  const camLabel = { idle: 'Stopped', starting: 'Starting...', live: 'Live', error: 'Unavailable' }[status]

  return (
    <>
      <div className="page-head"><div><h1>Live camera inspection</h1><p>Inspect frames from a camera. Frames are processed on the server and are not stored unless you save them.</p></div>{config && <DataBadge mode={config.mode_label} />}</div>
      {err && <div className="notice error" role="alert">{err}</div>}
      {status === 'error' && <div className="notice warn" role="alert">{camError}</div>}
      <div className="grid-3-2">
        <Card title="Camera preview" actions={<span className="status-chip"><span className={`dot ${status === 'live' ? 'ok pulse' : status === 'error' ? 'bad' : 'warn'}`} />{camLabel}</span>}>
          <div className="stack">
            <div className="viewer-stage" style={{ minHeight: 300 }}>
              <video ref={video} playsInline muted style={{ width: '100%', display: showSnap || status !== 'live' ? 'none' : 'block' }} />
              {showSnap && <img className="base" src={snap?.url || fileUrl} alt="Captured frame" />}
              {res && (status === 'live' || showSnap) && <BoxOverlay width={res.width} height={res.height} detections={res.detections} />}
              {!showSnap && status !== 'live' && <EmptyState glyph="◉" title={status === 'starting' ? 'Starting camera...' : 'No camera feed'}>Start the camera, or upload an image.</EmptyState>}
              {busy && <span className="viewer-tag"><Spinner label="Running detection..." /></span>}
            </div>
            <div className="row wrap">
              {status !== 'live' ? <button className="btn btn-primary" onClick={start} disabled={status === 'starting'}>Start camera</button> : <button className="btn" onClick={stop}>Stop camera</button>}
              <button className="btn" onClick={capture} disabled={status !== 'live'}>Capture frame</button>
              <button className="btn" onClick={() => snap && inspect(snap.blob)} disabled={!snap || busy}>Inspect frame</button>
              <button className="btn" onClick={() => snap && inspect(snap.blob, true)} disabled={!snap || busy}>Inspect and save</button>
              {(snap || fileUrl) && <button className="btn btn-ghost" onClick={() => { clearSnap(); setFileUrl(null) }}>Clear frame</button>}
              <label className="check right"><input type="checkbox" checked={auto} disabled={status !== 'live' || !!snap} onChange={(e) => setAuto(e.target.checked)} />Auto-inspect</label>
            </div>
            <div className="row wrap"><label className="btn btn-sm" htmlFor="fallback">Upload image instead</label><input id="fallback" type="file" accept=".jpg,.jpeg,.png" hidden onChange={(e) => { onFile(e.target.files[0]); e.target.value = '' }} /><span className="muted small">Fallback when no camera is available.</span></div>
          </div>
        </Card>
        <Card title="Live metrics">
          <div className="kpis" style={{ gridTemplateColumns: '1fr 1fr' }}>
            {[['Camera status', camLabel], ['Server FPS', stats.fps || '-'], ['Inspections', stats.inspection_count], ['Defects', stats.defect_count],
              ['Current severity', res ? <SeverityBadge level={res.summary.highest} /> : '-'], ['Confidence', top ? pct(top.confidence) : '-']]
              .map(([k, v]) => <div className="card kpi" key={k}><span className="k">{k}</span><span className="v" style={{ fontSize: '1.3rem' }}>{v}</span></div>)}
          </div>
          <div className="stack" style={{ marginTop: 16 }}>
            <h3>Inspection status</h3>
            {!res ? <p className="muted">No frame inspected yet.</p> : <>
              <p className="row wrap"><b>{res.detections.length ? `${res.detections.length} defect(s)` : 'No defects'}</b><span className="muted small">{res.processing_ms} ms · {res.model}</span></p>
              {res.detections.map((d, i) => <div key={i} className="row spread small"><span>{d.display_name}</span><span className="row"><ConfidenceBadge value={d.confidence} /><SeverityBadge level={d.severity} /></span></div>)}
              {res.mode === 'DEMO' && <div className="notice demo small">Demo detector: results are simulated.</div>}
            </>}
          </div>
        </Card>
      </div>
    </>
  )
}
