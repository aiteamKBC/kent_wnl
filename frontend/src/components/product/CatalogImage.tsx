import { useEffect, useState, type ImgHTMLAttributes } from 'react'
import { nameplateImageSource, studioImageUrl } from '@/lib/studioImages'
import { useLang } from '@/lib/useLang'
import { homeStudioImage } from '@/lib/homeStudioImages'
import { isDimensionPhoto } from '@/lib/catalogCutoutImages'

const previews = new Map<string, Promise<string | null>>()
const readyPreviews = new Map<string, string | null>()

function blankPreview(source: string): Promise<string | null> {
  let preview = previews.get(source)
  if (!preview) {
    preview = import('@/lib/nameplate')
      .then(({ renderNameplate }) => renderNameplate('', '', 'classic', source))
      .then((canvas) => canvas ? new Promise<string | null>((resolve) => {
        canvas.toBlob((blob) => resolve(blob ? URL.createObjectURL(blob) : null), 'image/webp', 0.94)
      }) : null)
      .catch(() => null)
      .then((image) => { readyPreviews.set(source, image); return image })
    previews.set(source, preview)
  }
  return preview
}

/** All isolated nameplate photos share the same blank surface as personalization. */
export function CatalogImage({
  src,
  source,
  fallbackSrc,
  srcSet,
  style,
  alt,
  studio = true,
  onError,
  ...props
}: ImgHTMLAttributes<HTMLImageElement> & { source?: string; fallbackSrc?: string; studio?: boolean }) {
  const original = nameplateImageSource(source ?? src)
  // Reuse only exact, reviewed photo identities. Engraving keeps its own renderer.
  const reviewedSource = studioImageUrl(source ?? src)
  const derivative = studio && !original
    ? homeStudioImage(source ?? src) ?? (reviewedSource !== (source ?? src) ? reviewedSource : undefined)
    : undefined
  const [failedDerivative, setFailedDerivative] = useState<string>()
  const [failedSource, setFailedSource] = useState<string>()
  const fallback = failedSource === src ? fallbackSrc : undefined
  const studioSource = derivative && derivative !== failedDerivative ? derivative : undefined
  const lang = useLang()
  const [result, setResult] = useState<{ source: string; image: string | null } | null>(null)
  useEffect(() => {
    if (!original) return
    let active = true
    void blankPreview(original).then((image) => {
      if (active) setResult({ source: original, image })
    })
    return () => {
      active = false
    }
  }, [original])
  const pending = Boolean(original && !readyPreviews.has(original) && result?.source !== original)
  const image = original ? readyPreviews.get(original) ?? (result?.source === original ? result.image : null) : null
  // Keep the last prepared photograph until the next colour's surface is ready.
  const visibleImage = image ?? (pending ? result?.image : null)
  return (
    <img
      {...props}
      src={fallback ?? visibleImage ?? studioSource ?? src}
      srcSet={fallback || original || studioSource ? undefined : srcSet}
      data-studio-cutout={studioSource ? 'true' : undefined}
      data-studio-dimensions={studioSource && isDimensionPhoto(source ?? src) ? 'true' : undefined}
      onError={(event) => {
        if (studioSource) setFailedDerivative(studioSource)
        else if (fallbackSrc && !fallback && fallbackSrc !== src) setFailedSource(src)
        else onError?.(event)
      }}
      alt={original && alt ? `${alt} — ${lang === 'ar' ? 'لوحة فارغة قابلة للتخصيص بنقش ذهبي أو فضي أو أسود' : 'Blank nameplate with gold, silver or black engraving options'}` : alt}
      aria-busy={pending || undefined}
      data-nameplate-surface={visibleImage ? 'original' : undefined}
      style={pending && !visibleImage ? { ...style, visibility: 'hidden' } : style}
    />
  )
}
