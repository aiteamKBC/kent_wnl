import { useLayoutEffect, useRef } from 'react'

/** The resting printed sheet follows a shallow bow. All source pixels remain;
 * this canvas is painted only on image load/resize, never on an idle frame loop. */
export function BookPageSurface({ src, alt, onSize, onError }: {
  src?: string
  alt: string
  onSize?: (ratio: number) => void
  onError: () => void
}) {
  const image = useRef<HTMLImageElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  useLayoutEffect(() => {
    const photo = image.current
    const surface = canvas.current
    if (!photo || !surface) return
    surface.style.opacity = '0'
    photo.style.opacity = '1'
    function draw() {
      if (!photo || !surface || !photo.complete || !photo.naturalWidth) return
      const ctx = surface.getContext('2d')
      if (!ctx) return
      const { width, height } = surface.getBoundingClientRect()
      if (!width || !height) return
      const dpr = Math.min(window.devicePixelRatio || 1, 2)
      surface.width = Math.round(width * dpr)
      surface.height = Math.round(height * dpr)
      // Integer physical-pixel columns avoid seams between fractional crops.
      const step = Math.max(1, Math.ceil(surface.width / 64))
      for (let x = 0; x < surface.width; x += step) {
        const column = Math.min(step, surface.width - x)
        const y = surface.height * (.024 - .008 * Math.sin(Math.PI * (x + column / 2) / surface.width))
        ctx.drawImage(photo, x * photo.naturalWidth / surface.width, 0, column * photo.naturalWidth / surface.width, photo.naturalHeight,
          x, y, column, surface.height * .97)
      }
      surface.style.opacity = '1'
      photo.style.opacity = '0'
    }
    photo.addEventListener('load', draw)
    const observer = new ResizeObserver(draw)
    observer.observe(surface)
    draw()
    return () => { photo.removeEventListener('load', draw); observer.disconnect() }
  }, [src])
  return <>
    <img ref={image} src={src} alt={alt} draggable={false} onLoad={event => {
      const photo = event.currentTarget
      onSize?.(photo.naturalWidth / photo.naturalHeight)
    }} onError={onError} />
    <canvas ref={canvas} className="pdf-book-surface" aria-hidden="true" />
  </>
}
