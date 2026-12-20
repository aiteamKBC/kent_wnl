import { stageAttributes } from '@/lib/productPresentation'
import { studioImage } from '@/lib/studioImages'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { SwatchRow } from '@/components/ui/Swatch'
import { lp, useLang } from '@/lib/useLang'
import type { ProductTile as Tile } from '@/lib/types'
import { TileImage } from './TileImage'
import { formatPrice } from '@/lib/format'

const SIZES = '(min-width: 1024px) 30vw, (min-width: 375px) 46vw, 92vw'

/** Grid tile (spec §7.3, §9.1): image on a soft tile → centred name → finish dots. */
export function ProductTile({ product, priority = false }: { product: Tile; priority?: boolean }) {
  const lang = useLang()
  const { t } = useTranslation()
  const image = studioImage(product.image)
  const presentation = stageAttributes(product, product.image)
  return (
    <Link
      to={lp(lang, `/products/${product.slug}`)}
      className="catalog-product-card group block focus-visible:outline-none"
    >
      <span {...presentation} className="tile aspect-square group-focus-visible:outline group-focus-visible:outline-2 group-focus-visible:outline-offset-2 group-focus-visible:outline-gold">
        {image && (
          <img
            src={image.renditions.card ?? image.src}
            srcSet={image.srcset || undefined}
            sizes={SIZES}
            alt=""
            loading={priority ? 'eager' : 'lazy'}
            decoding="async"
            className="tile-img transition-[transform,opacity] duration-900 ease-lux group-hover:scale-[1.03] motion-reduce:transition-none"
          />
        )}
        {product.hover_image && !presentation['data-stage-ready'] && (
          <TileImage
            image={product.hover_image}
            sizes={SIZES}
            alt=""
            className="!absolute inset-0 opacity-0 transition-opacity duration-900 ease-lux group-hover:opacity-100"
          />
        )}
      </span>
      <span className="product-card-body">
        <span className="product-card-name">{product.name}</span>
        <span className="product-collection-label">
          {t('product.collectionOf', { name: product.collection.name })}
        </span>
        {product.finishes.length > 0 && (
          <span className="product-card-finishes">
            <span>{t('product.finishesLabel')}</span>
            <SwatchRow finishes={product.finishes} />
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
    </Link>
  )
}
