import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
export default function ProtectedRoute() {
  const {user} = useAuth()
  const location = useLocation()
  if (!user) return <Navigate to="/login" replace state={{from: location.pathname}} />
  if (user.role !== 'customer') return <Navigate to="/" replace />
  return <Outlet />
}
