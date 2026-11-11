import { Link } from 'react-router-dom'
import { EmptyState } from '../components/ui'

export default function NotFound() {
  return <EmptyState glyph="404" title="Page not found" action={<Link className="btn btn-primary" to="/dashboard">Go to dashboard</Link>}>The page you opened does not exist.</EmptyState>
}
