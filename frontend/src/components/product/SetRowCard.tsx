import { stageAttributes } from '@/lib/productPresentation'
import { studioImage } from '@/lib/studioImages'
import { CatalogImage } from './CatalogImage'
import { ArrowLeft, ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { formatPrice } from '@/lib/format'
import { useSetCardSelection } from '@/lib/useSetCardSelection'
import { setTitle } from '@/lib/shop'
import type { ProductTile } from '@/lib/types'
import { lp, useLang } from '@/lib/useLang'

/** A desk set card: photo on top, name, subtitle, price and “Discover the set” below. */
export function SetRowCard({ product }: { product: ProductTile }) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const Arrow = lang === 'ar' ? ArrowLeft : ArrowRight
  const selection = useSetCardSelection(product, true)
  const { active, source, colors } = selection
  const to = lp(lang, selection.to)
  const image = studioImage(source)
  const title = setTitle(active, lang)

  return (
    <article className="kset-card">
      <Link to={to} className="kset-media" {...stageAttributes(active, source)} tabIndex={-1} aria-hidden="true">
        {image && (
          <CatalogImage
            src={image.renditions.card ?? image.src}
            srcSet={image.srcset || undefined}
            sizes="(min-width: 1024px) 30vw, (min-width: 640px) 45vw, 90vw"
            alt=""
            loading="lazy"
          />
        )}
      </Link>
      <div className="kset-body">
        <div className="kset-text">
          <h2 className="kset-title">
            <Link to={to}>
              {title}
              <span className="sr-only"> — {active.name}</span>
            </Link>
          </h2>
          <p className="kset-subtitle">{active.subtitle || active.name}</p>
          {colors.length > 0 && (
            <ul
              className="kset-colors"
              aria-label={tr(`الألوان المتاحة لـ ${title}`, `${title}: available colours`)}
            >
              {colors.map((c) => {
                const style = {
                  background: c.finish.swatch_image
                    ? `center / cover url(${c.finish.swatch_image})`
                    : c.finish.swatch_hex,
                }
                return (
                  <li key={`${c.slug}-${c.finish.slug}`}>
                    <button
                      type="button"
                      className="kset-color"
                      aria-pressed={selection.selected(c)}
                      onClick={() => selection.select(c)}
                      title={c.finish.name}
                      aria-label={c.finish.name}
                      style={style}
                    />
                  </li>
                )
              })}
            </ul>
          )}
        </div>
        <p className="kset-price">
          {active.price !== null ? (
            <span className="num">{formatPrice(active.price, lang)}</span>
          ) : (
            tr('السعر عند الطلب', 'Price on request')
          )}
        </p>
        <Link to={to} className="kset-btn">
          {tr('اكتشف الطقم', 'Discover the set')}
          <Arrow size={18} strokeWidth={1.5} aria-hidden="true" />
        </Link>
      </div>
    </article>
  )
}
