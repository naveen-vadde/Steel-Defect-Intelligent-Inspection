import { useState } from 'react'
import { useConfig } from '../context/ConfigContext'
import { useTheme } from '../context/ThemeContext'
import { Card, DataBadge, ErrorState, LoadingBlock } from '../components/ui'

export default function Settings() {
  const { config, error, reload } = useConfig()
  const { theme, toggle } = useTheme()
  const [thr, setThr] = useState(() => Number(localStorage.getItem('sdi_threshold')) || config?.confidence_threshold || 0.25)
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!config) return <LoadingBlock height={300} />
  const m = config.model
  return (
    <>
      <div className="page-head"><div><h1>Settings</h1><p>Read-only runtime configuration comes from the server <code>.env</code> file.</p></div><DataBadge mode={config.mode_label} /></div>
      <div className="grid-2">
        <Card title="Preferences">
          <div className="stack">
            <div className="row spread"><span>Theme</span><button className="btn" onClick={toggle}>{theme === 'dark' ? 'Switch to light' : 'Switch to dark'}</button></div>
            <div className="field"><label htmlFor="t">Default confidence threshold ({thr.toFixed(2)})</label>
              <input id="t" type="range" min="0.05" max="0.95" step="0.05" value={thr} onChange={(e) => { setThr(+e.target.value); localStorage.setItem('sdi_threshold', e.target.value) }} />
              <span className="small muted">Stored in this browser. Server default: {config.confidence_threshold}.</span></div>
          </div>
        </Card>
        <Card title="Model status">
          <div className="stack">
            <div className="row"><span className={`dot ${m.ready ? 'ok' : 'bad'}`} /><b>{m.name} {m.version}</b></div>
            <p className="muted">{m.message}</p>
            <p>Detection mode: <b>{config.detection_mode.toUpperCase()}</b> · Data mode: <b>{config.data_mode.toUpperCase()}</b></p>
            <p>Severity method: <b>{config.severity_method}</b></p>
            <p className="small muted">To use your trained model set <code>DETECTION_MODE=real</code> and place <code>best.pt</code> at <code>MODEL_PATH</code> (see the setup guide).</p>
          </div>
        </Card>
        <Card title="Defect classes (configs/classes.json)" flush>
          <div className="table-wrap"><table className="table"><thead><tr><th>Class ID</th><th>Name</th><th>Display</th><th>Severity weight</th></tr></thead>
            <tbody>{config.classes.map((c) => <tr key={c.id}><td className="num">{c.id}</td><td>{c.name}</td><td>{c.display}</td><td className="num">{c.severity_weight}</td></tr>)}</tbody></table></div>
          <p className="small muted" style={{ padding: 12 }}>The class ID must match the class IDs in your YOLO label files.</p>
        </Card>
        <Card title="Limits and defaults">
          <div className="stack small">
            <span>Allowed formats: {config.allowed_formats.join(', ')}</span><span>Max upload size: {config.max_upload_mb} MB</span><span>IoU threshold: {config.iou_threshold}</span>
            <span>Enhancement defaults: {Object.entries(config.enhancement_defaults).filter(([, v]) => v === true).map(([k]) => k).join(', ')}</span>
            <span>Version: {config.version}</span>
          </div>
        </Card>
      </div>
    </>
  )
}
