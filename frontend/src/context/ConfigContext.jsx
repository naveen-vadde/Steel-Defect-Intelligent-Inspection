import { createContext, useContext, useEffect, useState } from 'react'
import { api } from '../services/api'
import { useAuth } from './AuthContext'

const Ctx = createContext({ config: null, reload: () => {} })
export const useConfig = () => useContext(Ctx)

export function ConfigProvider({ children }) {
  const { user } = useAuth()
  const [config, setConfig] = useState(null)
  const [error, setError] = useState(null)
  const load = () => api.config().then((c) => { setConfig(c); setError(null) }).catch(setError)
  useEffect(() => { if (user) load(); else setConfig(null) }, [user])
  return <Ctx.Provider value={{ config, error, reload: load }}>{children}</Ctx.Provider>
}
