import { CatalogImage } from '@/components/product/CatalogImage'
import type { ImagePayload } from '@/lib/types'
import { cx } from '@/lib/format'
import { highPriority } from '@/lib/priority'
import { isAccessoryStudioImage, isSetStudioImage, studioImage } from '@/lib/studioImages'
import { stageAttributes } from '@/lib/productPresentation'
import { cardFraming } from '@/lib/cardFraming'

/**
 * A product render on a soft tile (spec §6.5): the white background multiplies
 * into --tile, so it sits cleanly in both themes.
 */
export function TileImage({
  image: original,
  sizes,
  alt,
  priority = false,
  className,
  imgClassName,
}: {
  image: ImagePayload | null | undefined
  sizes: string
  alt?: string
  priority?: boolean
  className?: string
  imgClassName?: string
}) {
  const source = original?.renditions.card ?? original?.src
  const stage = isSetStudioImage(source)
    ? 'set'
    : isAccessoryStudioImage(source)
      ? 'accessory'
      : undefined
  const image = stage ? studioImage(original) : original
  return (
    <span
      data-stage-static={stage ? 'true' : undefined}
      {...(stage ? stageAttributes(stage, original) : {})}
      style={stage ? stageAttributes(stage, original).style : cardFraming(source)}
      className={cx('tile', className)}
    >
      {image && (
        <CatalogImage
          src={image.renditions.card ?? image.src}
          fallbackSrc={image.original}
          srcSet={image.srcset || undefined}
          sizes={sizes}
          alt={alt ?? image.alt}
          loading={priority ? 'eager' : 'lazy'}
          {...(priority ? highPriority : {})}
          decoding="async"
          className={cx('tile-img', imgClassName)}
        />
      )}
    </span>
  )
}
