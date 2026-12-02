import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { apiRequest, clearSession, getStoredUser, storeSession, type ApiUser } from '../lib/api'
import { useNavigate } from 'react-router-dom'

type AuthValue = { user: ApiUser | null; signOut: () => Promise<void> }
const AuthContext = createContext<AuthValue | null>(null)
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<ApiUser | null>(getStoredUser)
  useEffect(() => { const update = () => setUser(getStoredUser()); window.addEventListener('foodrush-auth', update); return () => window.removeEventListener('foodrush-auth', update) }, [])
  const signOut = async () => {
    const refresh = sessionStorage.getItem('foodrush.refresh')
    try { if (refresh) await apiRequest('/auth/logout/', { method: 'POST', body: JSON.stringify({refresh}) }) } catch { /* local session is cleared even if the API is unavailable */ } finally { clearSession(); setUser(null) }
  }
  const value = useMemo(() => ({user, signOut}), [user])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used inside AuthProvider')
  return value
}
export function useAuthRedirect() { return useNavigate() }
export function saveAuthSession(session: {access:string;refresh:string;user:ApiUser}) { storeSession(session) }
