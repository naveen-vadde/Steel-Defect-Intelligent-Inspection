import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useConfig } from '../context/ConfigContext'
import { useTheme } from '../context/ThemeContext'
import { Icon } from '../components/Icons'
import { DataBadge } from '../components/ui'

const NAV = [
  ['/dashboard', 'Dashboard', 'dashboard'], ['/inspection', 'New inspection', 'inspect'], ['/live-inspection', 'Live camera', 'live'],
  ['/inspection-history', 'History', 'history'], ['/analytics', 'Analytics', 'analytics'], ['/reports', 'Reports', 'reports'], ['/settings', 'Settings', 'settings'],
]

export default function AppLayout() {
  const { user, logout } = useAuth()
  const { config } = useConfig()
  const { theme, toggle } = useTheme()
  const demo = config?.data_mode === 'demo'
  const model = config?.model
  return (
    <div className="app">
      <aside className="rail">
        <div className="brand">
          <span className="mark" aria-hidden="true"><svg width="20" height="20" viewBox="0 0 32 32" fill="none" stroke="#fff" strokeWidth="2.6"><path d="M6 24 L16 7 L26 24 Z" /><circle cx="16" cy="19" r="1.6" fill="#fff" /></svg></span>
          <b>Steel Defect<small>Intelligent Inspection</small></b>
        </div>
        <nav className="nav" aria-label="Main">
          {NAV.map(([to, label, icon]) => <NavLink key={to} to={to}><Icon name={icon} />{label}</NavLink>)}
        </nav>
        <div className="rail-foot">
          <span className="who">{user?.full_name}</span>
          <span>{user?.role}</span>
          <button className="btn btn-sm" onClick={toggle}><Icon name={theme === 'dark' ? 'sun' : 'moon'} />{theme === 'dark' ? 'Light mode' : 'Dark mode'}</button>
          <button className="btn btn-sm" onClick={logout}><Icon name="logout" />Sign out</button>
        </div>
      </aside>
      <div className="main">
        {demo && <div className="demo-banner" role="note">DEMO MODE: data, detections, severity and explanations are simulated. Not validated model results.</div>}
        <header className="topbar">
          <span className="status-chip"><span className={`dot ${config ? 'ok' : 'warn'}`} />System {config ? 'online' : 'connecting'}</span>
          <span className="status-chip"><span className={`dot ${model?.ready ? 'ok' : 'bad'}`} />Model: {model ? `${model.name} ${model.version}` : '-'}{model && !model.ready && ' (not ready)'}</span>
          <span className="status-chip">Detector mode: <b>{config?.detection_mode === 'real' ? 'REAL' : 'MOCK'}</b></span>
          <span className="status-chip">Threshold: <b className="num">{config ? config.confidence_threshold : '-'}</b></span>
          {config && <span className="right"><DataBadge mode={config.mode_label} /></span>}
        </header>
        <main className="content"><Outlet /></main>
      </div>
    </div>
  )
}
