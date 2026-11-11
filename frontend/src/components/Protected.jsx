import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Spinner } from './ui'

export default function Protected({ children }) {
  const { user, ready } = useAuth()
  const loc = useLocation()
  if (!ready) return <div className="state"><Spinner label="Loading session..." /></div>
  if (!user) return <Navigate to="/login" state={{ from: loc.pathname }} replace />
  return children
}
