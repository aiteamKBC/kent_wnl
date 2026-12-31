import { useLayoutEffect, useRef } from 'react'
import { BOOK_TURN_MS } from '@/lib/bookTurn'

/** One canvas draws a flexible sheet from the already decoded catalogue photos.
 * No DOM image copies or 3D clipping layers are created when a turn begins. */
export function BookTurningLeaf({ forward, wide, front, back, onFinish }: {
  forward: boolean
  wide: boolean
  front?: HTMLImageElement
  back?: HTMLImageElement
  onFinish: () => void
}) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const finish = useRef(onFinish)
  useLayoutEffect(() => { finish.current = onFinish }, [onFinish])

  useLayoutEffect(() => {
    const element = canvas.current
    if (!element) return
    const context = element.getContext('2d', { alpha: true })
    if (!context) { finish.current(); return }
    const rect = element.getBoundingClientRect()
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5)
    element.width = Math.round(rect.width * dpr)
    element.height = Math.round(rect.height * dpr)
    context.scale(dpr, dpr)
    context.imageSmoothingEnabled = true
    context.imageSmoothingQuality = 'medium'
    const bookWidth = rect.width / 1.12
    const height = rect.height / 1.24
    const width = wide ? bookWidth / 2 : bookWidth
    const originX = bookWidth * .06
    const originY = height * .12
    const spine = originX + (wide ? width : bookWidth)
    const side = !wide || forward ? -1 : 1
    const perspective = Math.max(1500, width * 4)
    const strips = 48
    let frame = 0
    let started: number | undefined
    let cancelled = false

    function draw(progress: number) {
      if (!context) return
      const travel = !wide && !forward ? 1 - progress : progress
      const angle = Math.PI * travel
      const curl = Math.sin(Math.PI * travel) * .38
      context.clearRect(0, 0, rect.width, rect.height)
      // Soft shadow on the receiving page; no CSS blur or per-strip layer shadows.
      const shadowWidth = width * .72
      const shadowSide = side * -1
      const shadow = context.createLinearGradient(spine, 0, spine + shadowSide * shadowWidth, 0)
      shadow.addColorStop(0, `rgba(30,18,10,${Math.sin(Math.PI * travel) * .22})`)
      shadow.addColorStop(1, 'rgba(30,18,10,0)')
      context.fillStyle = shadow
      context.fillRect(shadowSide > 0 ? spine : spine - shadowWidth, originY + height * .024, shadowWidth, height * .97)

      const points: { x: number; scale: number; z: number; u: number }[] = []
      let x = 0, z = 0
      for (let i = 0; i <= strips; i++) {
        const u = i / strips
        if (i > 0) {
          const bend = angle - curl * (i - .5) / strips
          x += side * Math.cos(bend) * width / strips
          z += Math.sin(bend) * width / strips
        }
        const scale = perspective / (perspective - z * .3)
        points.push({ x: spine + x * scale, scale, z, u })
      }
      // Draw far to near where the curl overlaps itself around the midpoint.
      const bands = points.slice(0, -1).map((a, i) => ({ a, b: points[i + 1], i }))
        .sort((a, b) => (a.a.z + a.b.z) - (b.a.z + b.b.z))
      const center = originY + height / 2
      const paperTop = (point: typeof points[number]) => center + (height * (.024 - .02 * Math.sin(Math.PI * point.u) - .009 * point.u) - height / 2) * point.scale
      const paperBottom = (point: typeof points[number]) => center + height * (.496 - .003 * Math.sin(Math.PI * point.u)) * point.scale
      context.fillStyle = '#faf4e9'
      context.beginPath()
      for (const [index, point] of points.entries()) {
        if (index === 0) context.moveTo(point.x, paperTop(point))
        else context.lineTo(point.x, paperTop(point))
      }
      for (const point of [...points].reverse()) context.lineTo(point.x, paperBottom(point))
      context.closePath()
      context.fill()
      for (const { a, b, i } of bands) {
        const facingFront = Math.cos(angle - curl * (i + .5) / strips) >= 0
        const image = facingFront ? front : back
        const lo = a.x < b.x ? a : b
        const hi = a.x < b.x ? b : a
        const dx = hi.x - lo.x
        if (dx < .02) continue
        if (image) {
          // Crop only for tessellation: the 48 bands collectively contain every
          // source pixel. Zoom continues to use the original untouched image.
          const reverseSource = side < 0 ? facingFront : !facingFront
          const sx = (reverseSource ? 1 - b.u : a.u) * image.naturalWidth
          const sw = image.naturalWidth / strips
          const topLo = center - height * (.476 + .008 * Math.sin(Math.PI * lo.u)) * lo.scale
          const topHi = center - height * (.476 + .008 * Math.sin(Math.PI * hi.u)) * hi.scale
          context.save()
          context.translate(lo.x, topLo)
          context.transform(1, (topHi - topLo) / dx, 0, 1, 0, 0)
          context.drawImage(image, sx, 0, sw, image.naturalHeight, -.35, 0, dx + .7, height * .97 * (lo.scale + hi.scale) / 2)
          context.restore()
        }
      }
    }
    // Prime the first frame before paint; the clock starts on the first RAF,
    // so setup time can never shorten or prematurely end the page turn.
    draw(0)
    element.dispatchEvent(new CustomEvent('bookturnready', { bubbles: true }))
    function tick(now: number) {
      if (cancelled) return
      if (started === undefined) {
        started = now
        element?.dispatchEvent(new CustomEvent('bookturnstart', { bubbles: true }))
      }
      const fraction = Math.min(1, (now - started) / BOOK_TURN_MS)
      const eased = fraction * fraction * (3 - 2 * fraction)
      draw(eased)
      if (fraction < 1) frame = requestAnimationFrame(tick)
      else {
        element?.dispatchEvent(new CustomEvent('bookturnend', { bubbles: true }))
        finish.current()
      }
    }
    frame = requestAnimationFrame(tick)
    return () => { cancelled = true; cancelAnimationFrame(frame) }
  }, [forward, wide, front, back])

  return <canvas ref={canvas} className="pdf-book-leaf" aria-hidden="true" />
}
