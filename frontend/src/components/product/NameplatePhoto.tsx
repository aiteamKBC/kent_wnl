import type { NameplateOptions } from '@/lib/nameplateDecoration'
import { cx } from '@/lib/format'
import { useEffect, useRef, useState } from 'react'
import { useLang } from '@/lib/useLang'
import { backdropAttributes } from '@/lib/productPresentation'
import { studioImageUrl } from '@/lib/studioImages'
import { nameplateFace } from '@/lib/nameplateFaces'
import { catalogCanvasImage } from '@/lib/catalogCutoutImages'
import { engravingOptions } from '@/lib/engravingOptions'
import {
  fitSize,
  fontFor,
  NAMEPLATE_PHOTO,
  PANEL,
  TILT_DEG,
  renderNameplate,
  paintNameplateText,
  loadEngravingFonts,
  loadNameplateLogos,
  type EngravingStyle,
} from '@/lib/nameplate'

const NO_LOGOS: File[] = []
const NO_OPTIONS: NameplateOptions = {}

/** Live nameplate preview on a photograph, as in the approved design (spec §9.5). */
export function NameplatePhoto({
  name,
  title,
  style = 'classic',
  className,
  engraving,
  compact = false,
  src = NAMEPLATE_PHOTO.src,
  productPhoto = false,
  alt = '',
  logos = NO_LOGOS,
  options = NO_OPTIONS,
}: {
  name: string
  title?: string
  style?: EngravingStyle
  engraving?: string
  className?: string
  compact?: boolean
  src?: string
  productPhoto?: boolean
  alt?: string
  logos?: File[]
  options?: NameplateOptions
}) {
  const lang = useLang()
  const colorLabel = engravingOptions.find((option) => option.value === engraving)?.[lang]
  const previewAlt = [alt || (lang === 'ar' ? 'معاينة لوحة الاسم' : 'Nameplate preview'), colorLabel].filter(Boolean).join(' — ')
  const nameFont = fontFor(style, name)
  const titleFont = fontFor(style, title ?? '', 400)
  if (productPhoto || nameplateFace(src) || options !== NO_OPTIONS) {
    return (
      <ProductNameplatePhoto
        name={name}
        title={title ?? ''}
        style={style}
        src={src}
        alt={previewAlt}
        className={className}
        engraving={engraving}
        logos={logos}
        options={options}
        productPhoto={productPhoto || Boolean(nameplateFace(src))}
      />
    )
  }
  return (
    <figure
      {...backdropAttributes(src)}
      className={cx('nameplate-photo', compact && 'is-compact', className)}
    >
      <img
        src={studioImageUrl(src)}
        width={NAMEPLATE_PHOTO.width}
        height={NAMEPLATE_PHOTO.height}
        alt={previewAlt}
        loading="lazy"
        decoding="async"
      />
      <div
        className="nameplate-photo-panel"
        style={{
          left: `${PANEL.left * 100}%`,
          top: `${PANEL.top * 100}%`,
          width: `${(PANEL.right - PANEL.left) * 100}%`,
          height: `${(PANEL.bottom - PANEL.top) * 100}%`,
          transform: `rotate(${TILT_DEG}deg)`,
        }}
      >
        <span
          dir="auto"
          className="nameplate-photo-line"
          style={{
            color:
              engraving === 'silver'
                ? '#c0c5ce'
                : engraving === 'black'
                  ? '#151515'
                  : engraving === 'gold'
                    ? '#d2ad6a'
                    : undefined,
            fontFamily: nameFont.family,
            fontWeight: nameFont.weight,
            lineHeight: nameFont.leading,
            fontSize: `${fitSize(name, 5.4, 14) * nameFont.scale}cqw`,
          }}
        >
          {name}
        </span>
        {title && (
          <span
            dir="auto"
            className="nameplate-photo-line is-title"
            style={{
              color:
                engraving === 'silver'
                  ? '#c0c5ce'
                  : engraving === 'black'
                    ? '#151515'
                    : engraving === 'gold'
                      ? '#d2ad6a'
                      : undefined,
              fontFamily: titleFont.family,
              fontWeight: titleFont.weight,
              lineHeight: titleFont.leading,
              fontSize: `${fitSize(title, 2.9, 24) * titleFont.scale}cqw`,
            }}
          >
            {title}
          </span>
        )}
      </div>
    </figure>
  )
}

function ProductNameplatePhoto({
  name,
  title,
  style,
  src,
  alt,
  className,
  engraving,
  logos,
  options,
  productPhoto,
}: {
  name: string
  title: string
  style: EngravingStyle
  src: string
  alt: string
  engraving?: string
  className?: string
  logos: File[]
  options: NameplateOptions
  productPhoto: boolean
}) {
  const lang = useLang()
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [preview, setPreview] = useState<{ source: string; canvas: HTMLCanvasElement } | null>(null)
  const [failed, setFailed] = useState(false)
  const [artwork, setArtwork] = useState<{ files: File[]; images: HTMLImageElement[] } | null>(null)
  const [failedLogos, setFailedLogos] = useState<File[] | null>(null)
  useEffect(() => {
    let active = true
    void loadNameplateLogos(logos).then((images) => {
      if (active) {
        setArtwork({ files: logos, images })
        setFailedLogos(null)
      }
    }).catch(() => {
      if (active) setFailedLogos(logos)
    })
    return () => { active = false }
  }, [logos])
  useEffect(() => {
    let active = true
    void renderNameplate('', '', 'classic', productPhoto ? src : undefined, src).then((canvas) => {
      if (!active) return
      setFailed(!canvas)
      setPreview(canvas ? { source: src, canvas } : null)
    })
    return () => {
      active = false
    }
  }, [src, productPhoto])
  useEffect(() => {
    let active = true
    let frame = 0
    const canvas = canvasRef.current
    if (!canvas || preview?.source !== src) return
    const draw = () => {
      if (!active) return
      if (canvas.width !== preview.canvas.width || canvas.height !== preview.canvas.height) {
        canvas.width = preview.canvas.width
        canvas.height = preview.canvas.height
      }
      const ctx = canvas.getContext('2d')
      if (!ctx) return
      ctx.clearRect(0, 0, canvas.width, canvas.height)
      ctx.drawImage(preview.canvas, 0, 0)
      paintNameplateText(ctx, name, title, style, src, engraving, artwork?.files === logos ? artwork.images : [], options)
    }
    const scheduleDraw = () => {
      if (!active) return
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(draw)
    }
    scheduleDraw()
    void loadEngravingFonts(name, title, style).then((loaded) => {
      if (loaded) scheduleDraw()
    })
    return () => {
      active = false
      cancelAnimationFrame(frame)
    }
  }, [preview, name, title, style, src, engraving, logos, artwork, options])
  return (
    <figure
      {...backdropAttributes(src)}
      className={cx('nameplate-photo is-product-photo is-engraving-preview', className)}
      data-catalog-cutout={catalogCanvasImage(src) ? 'true' : undefined}
      aria-busy={!preview && !failed}
    >
      {preview?.source === src && (
        <canvas
          ref={canvasRef}
          role="img"
          aria-label={[alt, name, title].filter(Boolean).join(' — ')}
        />
      )}
      {failed && (
        <p role="status" className="signature-plate-status">
          {lang === 'ar'
            ? 'معاينة هذه اللوحة غير متاحة حاليًا؛ يمكن إرسال تفاصيل التخصيص للمراجعة.'
            : 'Preview unavailable for this nameplate; you can submit your design for review.'}
        </p>
      )}
      {failedLogos === logos && <p role="alert" className="signature-logo-error">{lang === 'ar'
        ? 'تعذر عرض الشعار. ارفع صورة PNG أو JPG أو SVG صالحة قبل إرسال الطلب.'
        : 'Could not display the logo. Upload a valid PNG, JPG or SVG before submitting.'}</p>}
    </figure>
  )
}
