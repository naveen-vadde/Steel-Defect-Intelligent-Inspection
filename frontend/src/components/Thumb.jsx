import { useAuthImage } from '../hooks/useAuthImage'

export default function Thumb({ code, kind = 'original' }) {
  const { src } = useAuthImage(code ? `/api/v1/inspections/${code}/images/${kind}` : null)
  return src ? <img className="thumb" src={src} alt={`Thumbnail for ${code}`} /> : <div className="thumb" aria-hidden="true" />
}
