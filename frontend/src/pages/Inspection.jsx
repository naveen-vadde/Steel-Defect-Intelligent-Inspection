import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import { useConfig } from '../context/ConfigContext'
import { useToast } from '../context/ToastContext'
import { Card, ProgressSteps, Spinner, SeverityBadge, VerdictBadge, DataBadge, EmptyState } from '../components/ui'
import ImageViewer from '../components/ImageViewer'
import CompareView from '../components/CompareView'
import DetectionList from '../components/DetectionList'
import { ms, pct } from '../utils/format'

const STEPS = ['Uploading image...', 'Enhancing image...', 'Running detection...', 'Calculating severity...', 'Generating explanation...']
const ACCEPT = '.jpg,.jpeg,.png'

export default function Inspection() {
  const { config } = useConfig()
  const toast = useToast()
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [enh, setEnh] = useState({ clahe: true, clahe_clip: 2, denoise: true, denoise_strength: 5, sharpen: true, sharpen_amount: 0.8, brightness: 0, contrast: 1 })
  const [enhOn, setEnhOn] = useState(true)
  const [threshold, setThreshold] = useState(() => Number(localStorage.getItem('sdi_threshold')) || 0.25)
  const [batch, setBatch] = useState('')
  const [line, setLine] = useState('')
  const [enhPreview, setEnhPreview] = useState(null)
  const [previewBusy, setPreviewBusy] = useState(false)
  const [step, setStep] = useState(-1)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState(null)
  const [over, setOver] = useState(false)
  const timer = useRef(null)
  const inputRef = useRef(null)
  const busy = step >= 0

  useEffect(() => () => clearInterval(timer.current), [])
  useEffect(() => { if (!file) { setPreview(null); return undefined } const u = URL.createObjectURL(file); setPreview(u); return () => URL.revokeObjectURL(u) }, [file])

  const pick = (f) => {
    if (!f) return
    if (!/\.(jpe?g|png)$/i.test(f.name)) { setError('Unsupported file type. Choose a .jpg, .jpeg or .png image.'); return }
    const max = config?.max_upload_mb || 10
    if (f.size > max * 1048576) { setError(`File is larger than ${max} MB.`); return }
    setError(''); setResult(null); setEnhPreview(null); setSelected(null); setFile(f)
  }

  const previewEnh = async () => {
    setPreviewBusy(true); setError('')
    try { const r = await api.enhance(file, enh); setEnhPreview(r.enhanced) } catch (e) { setError(e.message) } finally { setPreviewBusy(false) }
  }

  const run = async () => {
    setError(''); setResult(null); setSelected(null); setStep(0)
    try {
      const created = await api.createInspection(file)
      setStep(enhOn ? 1 : 2)
      timer.current = setInterval(() => setStep((s) => Math.min(s + 1, STEPS.length - 1)), 700)
      const res = await api.runInspection(created.inspection_id, {
        enhance: enhOn, enhancement: enh, confidence_threshold: threshold,
        batch_code: batch || null, production_line: line || null,
      })
      setResult(res)
      toast.success(`${res.inspection_id} completed: ${res.summary.total_defects} defect(s)`)
    } catch (e) { setError(e.message); toast.error(e.message) } finally { clearInterval(timer.current); setStep(-1) }
  }

  const set = (k, v) => setEnh((p) => ({ ...p, [k]: v }))
  const dets = result?.detections || []

  return (
    <>
      <div className="page-head"><div><h1>New inspection</h1><p>Upload an image, optionally enhance it, then run detection.</p></div>{config && <DataBadge mode={config.mode_label} />}</div>
      {error && <div className="notice error" role="alert">{error}</div>}
      <div className="workspace">
        <Card title="1. Input">
          <div className="stack">
            {!file ? (
              <div className={`dropzone ${over ? 'over' : ''}`} role="button" tabIndex={0} onClick={() => inputRef.current.click()}
                onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && inputRef.current.click()}
                onDragOver={(e) => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)}
                onDrop={(e) => { e.preventDefault(); setOver(false); pick(e.dataTransfer.files[0]) }}>
                <b>Drop an image here or click to choose</b><p className="small">JPG or PNG, up to {config?.max_upload_mb || 10} MB</p>
              </div>
            ) : (
              <>
                <img src={enhPreview && enhOn ? undefined : preview} alt="" style={{ display: 'none' }} />
                {enhPreview ? <CompareView srcA={preview} srcB={enhPreview} /> : <img src={preview} alt="Selected steel surface" style={{ borderRadius: 8, border: '1px solid var(--line)' }} />}
                <div className="row spread"><span className="small muted" style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>{file.name}</span><button className="btn btn-sm" onClick={() => inputRef.current.click()} disabled={busy}>Replace</button></div>
              </>
            )}
            <input ref={inputRef} type="file" accept={ACCEPT} hidden onChange={(e) => { pick(e.target.files[0]); e.target.value = '' }} aria-label="Choose image" />

            <fieldset style={{ border: 0, padding: 0, margin: 0 }} disabled={busy}>
              <div className="stack" style={{ gap: 10 }}>
                <label className="check"><input type="checkbox" checked={enhOn} onChange={(e) => setEnhOn(e.target.checked)} />Enhance image</label>
                {enhOn && <div className="stack" style={{ gap: 8, paddingLeft: 4 }}>
                  <label className="check"><input type="checkbox" checked={enh.clahe} onChange={(e) => set('clahe', e.target.checked)} />Contrast (CLAHE)</label>
                  <label className="check"><input type="checkbox" checked={enh.denoise} onChange={(e) => set('denoise', e.target.checked)} />Noise reduction</label>
                  <label className="check"><input type="checkbox" checked={enh.sharpen} onChange={(e) => set('sharpen', e.target.checked)} />Sharpening</label>
                  <div className="field"><label htmlFor="br">Brightness ({enh.brightness})</label><input id="br" type="range" min="-60" max="60" value={enh.brightness} onChange={(e) => set('brightness', +e.target.value)} /></div>
                  <button className="btn btn-sm" onClick={previewEnh} disabled={!file || previewBusy}>{previewBusy ? 'Enhancing image...' : 'Preview enhancement'}</button>
                </div>}
                <div className="field"><label htmlFor="thr">Confidence threshold ({threshold.toFixed(2)})</label><input id="thr" type="range" min="0.05" max="0.95" step="0.05" value={threshold} onChange={(e) => { setThreshold(+e.target.value); localStorage.setItem('sdi_threshold', e.target.value) }} /></div>
                <div className="row"><div className="field grow"><label htmlFor="batch">Batch ID</label><input id="batch" className="input" maxLength={40} pattern="[A-Za-z0-9_\-]*" placeholder="B-2610-01" value={batch} onChange={(e) => setBatch(e.target.value)} /></div>
                  <div className="field grow"><label htmlFor="line">Line</label><input id="line" className="input" maxLength={60} placeholder="Line 1" value={line} onChange={(e) => setLine(e.target.value)} /></div></div>
              </div>
            </fieldset>
            <button className="btn btn-primary" disabled={!file || busy} onClick={run}>{busy ? 'Inspecting...' : 'Run inspection'}</button>
          </div>
        </Card>

        <Card title="2. Result image" actions={result && <span className="small muted num">{result.inspection_id}</span>}>
          {busy ? <ProgressSteps steps={STEPS} current={step} /> : result ? (
            <ImageViewer key={result.inspection_id} images={result.images} detections={dets} selected={selected} width={result.width} height={result.height} />
          ) : <EmptyState glyph="◫" title="No result yet">The annotated image appears here after inspection.</EmptyState>}
        </Card>

        <Card title="3. Findings">
          {busy ? <Spinner label="Working..." /> : !result ? <EmptyState glyph="∅" title="Nothing to show">Run an inspection to see defects.</EmptyState> : (
            <div className="stack">
              <div className="row wrap"><VerdictBadge verdict={result.summary.verdict} /><SeverityBadge level={result.summary.highest_severity} /><DataBadge mode={result.mode} /></div>
              <div className="small muted">{result.summary.total_defects} defect(s) · avg confidence {pct(result.summary.average_confidence)} · {ms(result.processing_ms)} · {result.model} {result.model_version}</div>
              <DetectionList detections={dets} selected={selected} onSelect={setSelected} />
              <div className="notice demo" role="note"><span><b>XAI: {result.xai.explanation_type}.</b> {result.xai.explanation}</span></div>
              <p className="small muted">Severity method: {result.severity_method}</p>
              <Link className="btn" to={`/inspection/${result.inspection_id}`}>Open full details</Link>
            </div>
          )}
        </Card>
      </div>
    </>
  )
}
