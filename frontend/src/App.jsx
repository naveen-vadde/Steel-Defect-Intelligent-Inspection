import { Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from './layouts/AppLayout'
import Protected from './components/Protected'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Inspection from './pages/Inspection'
import LiveInspection from './pages/LiveInspection'
import InspectionHistory from './pages/InspectionHistory'
import InspectionDetails from './pages/InspectionDetails'
import Analytics from './pages/Analytics'
import Reports from './pages/Reports'
import Settings from './pages/Settings'
import NotFound from './pages/NotFound'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Protected><AppLayout /></Protected>}>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/inspection" element={<Inspection />} />
        <Route path="/live-inspection" element={<LiveInspection />} />
        <Route path="/inspection-history" element={<InspectionHistory />} />
        <Route path="/inspection/:id" element={<InspectionDetails />} />
        <Route path="/analytics" element={<Analytics />} />
        <Route path="/reports" element={<Reports />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
