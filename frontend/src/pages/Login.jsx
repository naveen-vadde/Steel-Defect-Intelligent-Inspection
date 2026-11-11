import { useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { api } from '../services/api'
import { Spinner } from '../components/ui'

export default function Login() {
  const { login, demoLogin, user } = useAuth()
  const nav = useNavigate()
  const loc = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [remember, setRemember] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [health, setHealth] = useState(null)
  const dest = loc.state?.from || '/dashboard'

  useEffect(() => { api.health().then(setHealth).catch((e) => setError(e.message)) }, [])
  useEffect(() => { if (user) nav(dest, { replace: true }) }, [user, nav, dest])

  const run = async (fn) => { setBusy(true); setError(''); try { await fn() } catch (e) { setError(e.message) } finally { setBusy(false) } }

  return (
    <div className="login">
      <div className="login-art">
        <div>
          <h1>Surface inspection for steel production</h1>
          <p>Detect small surface defects, grade their severity, and keep a traceable inspection record for every batch.</p>
        </div>
        <p className="small">Research direction: SDF-YOLOv8, a lightweight detector for small industrial surface defects.</p>
        <svg className="plate" viewBox="0 0 400 300" fill="none" stroke="#3bb4d6" strokeWidth="1.2" aria-hidden="true">
          {Array.from({ length: 9 }).map((_, i) => <line key={i} x1="0" x2="400" y1={30 + i * 30} y2={30 + i * 30} />)}
          <rect x="120" y="90" width="110" height="60" strokeDasharray="6 4" stroke="#ff9559" strokeWidth="2" />
          <rect x="260" y="170" width="70" height="40" strokeDasharray="6 4" stroke="#f0b74a" strokeWidth="2" />
        </svg>
      </div>
      <div className="login-form">
        <form onSubmit={(e) => { e.preventDefault(); run(() => login(email, password, remember)) }} aria-label="Sign in">
          <div><h2>Sign in</h2><p className="muted">Use your inspection account.</p></div>
          {health?.data_mode === 'demo' && <div className="notice demo" role="note">Demo environment. Data is simulated.</div>}
          {error && <div className="notice error" role="alert">{error}</div>}
          <div className="field"><label htmlFor="email">Email</label><input id="email" className="input" type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} /></div>
          <div className="field"><label htmlFor="pw">Password</label><input id="pw" className="input" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} /></div>
          <label className="check"><input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />Remember me</label>
          <button className="btn btn-primary btn-block" disabled={busy}>{busy ? <Spinner label="Signing in..." /> : 'Sign in'}</button>
          {health?.demo_login_available && <button type="button" className="btn btn-block" disabled={busy} onClick={() => run(demoLogin)}>Continue with demo account</button>}
        </form>
      </div>
    </div>
  )
}
