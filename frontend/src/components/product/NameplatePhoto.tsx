import { cx } from '@/lib/format'
import { backdropAttributes } from '@/lib/productPresentation'
import { studioImageUrl } from '@/lib/studioImages'
import {
  fitSize,
  fontFor,
  NAMEPLATE_PHOTO,
  PANEL,
  TILT_DEG,
  type EngravingStyle,
} from '@/lib/nameplate'

/** Live nameplate preview on a photograph, as in the approved design (spec §9.5). */
export function NameplatePhoto({
  name,
  title,
  style = 'classic',
  className,
  compact = false,
  src = NAMEPLATE_PHOTO.src,
  productPhoto = false,
  alt = '',
}: {
  name: string
  title?: string
  style?: EngravingStyle
  className?: string
  compact?: boolean
  src?: string
  productPhoto?: boolean
  alt?: string
}) {
  const nameFont = fontFor(style, name)
  const titleFont = fontFor(style, title ?? '', 400)
  return (
    <figure {...backdropAttributes(src)} className={cx('nameplate-photo', compact && 'is-compact', productPhoto && 'is-product-photo', className)}>
      <img
        src={studioImageUrl(src)}
        width={NAMEPLATE_PHOTO.width}
        height={NAMEPLATE_PHOTO.height}
        alt={alt}
        loading="lazy"
        decoding="async"
      />
      <div
        className="nameplate-photo-panel"
        style={productPhoto ? undefined : {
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
