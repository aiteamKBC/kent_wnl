import { CatalogImage } from '@/components/product/CatalogImage'
import { stageAttributes } from '@/lib/productPresentation'
import { studioImage } from '@/lib/studioImages'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { SwatchButton } from '@/components/ui/Swatch'
import { lp, useLang } from '@/lib/useLang'
import type { ProductTile as Tile } from '@/lib/types'
import { TileImage } from './TileImage'
import { useInlineColor } from '@/lib/useInlineColor'
import { formatPrice } from '@/lib/format'

const SIZES = '(min-width: 1024px) 30vw, (min-width: 375px) 46vw, 92vw'

/** Grid tile (spec §7.3, §9.1): image on a soft tile → centred name → finish dots. */
export function ProductTile({ product: originalProduct, priority = false }: { product: Tile; priority?: boolean }) {
  const color = useInlineColor(originalProduct.slug)
  const product = color.selected?.product ?? originalProduct
  const finish = color.selected?.finish ?? product.default_finish
  const variants = product.color_variants?.length ? product.color_variants : product.finishes.map((finish) => ({ slug: product.slug, finish }))
  const selectedPhoto = color.selected?.product.images_by_finish[finish ?? '']?.[0] ?? color.selected?.product.images[0] ?? product.image
  const lang = useLang()
  const { t } = useTranslation()
  const image = studioImage(selectedPhoto)
  const presentation = stageAttributes(product, selectedPhoto)
  return (
    <article className="catalog-product-card group block" aria-busy={color.busy}>
      <Link to={lp(lang, `/products/${product.slug}${finish ? `?finish=${finish}` : ''}`)} aria-label={product.name}>
      <span {...presentation} className="tile aspect-square group-focus-visible:outline group-focus-visible:outline-2 group-focus-visible:outline-offset-2 group-focus-visible:outline-gold">
        {image && (
          <CatalogImage
            src={image.renditions.card ?? image.src}
            srcSet={image.srcset || undefined}
            sizes={SIZES}
            alt=""
            loading={priority ? 'eager' : 'lazy'}
            decoding="async"
            className="tile-img transition-[transform,opacity] duration-900 ease-lux group-hover:scale-[1.03] motion-reduce:transition-none"
          />
        )}
        {!color.selected && product.hover_image && !presentation['data-stage-ready'] && (
          <TileImage
            image={product.hover_image}
            sizes={SIZES}
            alt=""
            className="!absolute inset-0 opacity-0 transition-opacity duration-900 ease-lux group-hover:opacity-100"
          />
        )}
      </span>
      </Link>
      <span className="product-card-body">
        <Link to={lp(lang, `/products/${product.slug}`)} className="product-card-name">{product.name}</Link>
        <span className="product-collection-label">
          {t('product.collectionOf', { name: product.collection.name })}
        </span>
        {product.finishes.length > 0 && (
          <span className="product-card-finishes">
            <span>{t('product.finishesLabel')}</span>
            <span className="flex flex-wrap items-center justify-center gap-1">
              {variants.map((variant) => <SwatchButton key={`${variant.slug}:${variant.finish.slug}`} finish={variant.finish} selected={variant.slug === product.slug && variant.finish.slug === finish} onSelect={() => { void color.select(variant.slug, variant.finish.slug) }} />)}
            </span>
          </span>
        )}
      </span>
      {product.is_full_set && (
        <span className="product-card-price">
          {product.price === null ? t('product.priceOnRequest') : (
            <>
              {product.compare_at_price != null && (
                <span className="text-muted line-through opacity-60 me-1 text-sm">
                  {formatPrice(product.compare_at_price, lang)}
                </span>
              )}
              {formatPrice(product.price, lang)}
            </>
          )}
        </span>
      )}
      {color.error && <small role="alert">{lang === 'ar' ? 'تعذر تحميل اللون، حاولي مرة أخرى.' : 'Unable to load color. Please retry.'}</small>}
    </article>
  )
}
