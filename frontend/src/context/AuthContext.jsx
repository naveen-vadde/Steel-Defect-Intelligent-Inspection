import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, tokenStore } from '../services/api'

const Ctx = createContext(null)
export const useAuth = () => useContext(Ctx)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(false)

  useEffect(() => {
    if (!tokenStore.get()) { setReady(true); return }
    api.me().then(setUser).catch(() => tokenStore.clear()).finally(() => setReady(true))
  }, [])

  useEffect(() => {
    const h = () => setUser(null)
    window.addEventListener('sdi:unauthorized', h)
    return () => window.removeEventListener('sdi:unauthorized', h)
  }, [])

  const accept = (res, remember) => { tokenStore.set(res.access_token, remember); setUser(res.user) }
  const login = useCallback(async (email, password, remember) => accept(await api.login(email, password, remember), remember), [])
  const demoLogin = useCallback(async () => accept(await api.demoLogin(), false), [])
  const logout = useCallback(() => { tokenStore.clear(); setUser(null) }, [])
  const value = useMemo(() => ({ user, ready, login, demoLogin, logout }), [user, ready, login, demoLogin, logout])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
