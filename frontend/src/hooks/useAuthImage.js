import { useEffect, useState } from 'react'
import { api } from '../services/api'

/** Loads a protected image URL as a blob object URL (the API needs the Authorization header). */
export function useAuthImage(url) {
  const [state, setState] = useState({ src: null, loading: !!url, error: false })
  useEffect(() => {
    let cancelled = false
    let objUrl = null
    if (!url) { setState({ src: null, loading: false, error: false }); return undefined }
    setState({ src: null, loading: true, error: false })
    api.imageBlob(url).then((b) => {
      if (cancelled) return
      objUrl = URL.createObjectURL(b)
      setState({ src: objUrl, loading: false, error: false })
    }).catch(() => !cancelled && setState({ src: null, loading: false, error: true }))
    return () => { cancelled = true; if (objUrl) URL.revokeObjectURL(objUrl) }
  }, [url])
  return state
}
