import { useEffect, useRef, useState } from 'react'
import { Camera } from 'lucide-react'
import { useLang } from '@/lib/useLang'

export function DeskCamera({ onPhoto }: { onPhoto: (photo: File) => void }) {
  const lang = useLang()
  const tr = (ar: string, en: string) => lang === 'ar' ? ar : en
  const video = useRef<HTMLVideoElement>(null)
  const active = useRef(true)
  const heldStream = useRef<MediaStream | null>(null)
  const [stream, setStream] = useState<MediaStream | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => {
    active.current = true
    return () => { active.current = false; heldStream.current?.getTracks().forEach((track) => track.stop()) }
  }, [])
  useEffect(() => {
    if (video.current) video.current.srcObject = stream
  }, [stream])
  const stop = () => {
    heldStream.current?.getTracks().forEach((track) => track.stop())
    heldStream.current = null
    setStream(null)
  }
  async function start() {
    setBusy(true)
    setError('')
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw new Error('unavailable')
      const next = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' } }, audio: false })
      if (!active.current) { next.getTracks().forEach((track) => track.stop()); return }
      heldStream.current = next
      setStream(next)
    } catch {
      if (active.current) setError(tr('تعذر فتح الكاميرا. اسمحي باستخدامها من إعدادات المتصفح، أو اختاري صورة موجودة.', 'Unable to open the camera. Allow camera access in your browser, or choose an existing photo.'))
    } finally { if (active.current) setBusy(false) }
  }
  function capture() {
    const source = video.current
    if (!source?.videoWidth) return
    const canvas = document.createElement('canvas')
    canvas.width = source.videoWidth
    canvas.height = source.videoHeight
    canvas.getContext('2d')?.drawImage(source, 0, 0)
    canvas.toBlob((blob) => {
      if (!blob || !active.current) return
      stop()
      onPhoto(new File([blob], 'desk-photo.jpg', { type: 'image/jpeg' }))
    }, 'image/jpeg', 0.92)
  }
  return <div>
    {!stream && <button type="button" className="k-btn k-btn-outline" disabled={busy} onClick={() => void start()}><Camera size={20} aria-hidden="true" />{busy ? tr('جارٍ فتح الكاميرا…', 'Opening camera…') : tr('فتح كاميرا المكتب', 'Open desk camera')}</button>}
    {stream && <>
      <video ref={video} autoPlay playsInline muted className="w-full rounded-lg" aria-label={tr('معاينة الكاميرا', 'Camera preview')} />
      <div className="tryon-actions mt-3">
        <button type="button" className="k-btn k-btn-primary" onClick={capture}>{tr('التقط الصورة', 'Take photo')}</button>
        <button type="button" className="k-btn k-btn-outline" onClick={stop}>{tr('إغلاق الكاميرا', 'Close camera')}</button>
      </div>
    </>}
    {error && <p role="alert">{error}</p>}
  </div>
}
