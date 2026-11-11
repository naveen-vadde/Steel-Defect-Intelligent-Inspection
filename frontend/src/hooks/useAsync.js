import { useCallback, useEffect, useRef, useState } from 'react'

/** Runs an async loader on mount / when deps change; exposes {data, loading, error, reload}. */
export function useAsync(fn, deps = []) {
  const [state, setState] = useState({ data: null, loading: true, error: null })
  const alive = useRef(true)
  const run = useCallback(() => {
    setState((s) => ({ ...s, loading: true, error: null }))
    return fn().then(
      (data) => alive.current && setState({ data, loading: false, error: null }),
      (error) => alive.current && setState({ data: null, loading: false, error }),
    )
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
  useEffect(() => { alive.current = true; run(); return () => { alive.current = false } }, [run])
  return { ...state, reload: run }
}
