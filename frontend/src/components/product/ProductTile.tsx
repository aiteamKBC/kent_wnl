import { CatalogImage } from '@/components/product/CatalogImage'
import { stageAttributes } from '@/lib/productPresentation'
import { studioImage } from '@/lib/studioImages'
import { Link } from 'react-router-dom'
import { CatalogCardInfo } from './CatalogCardInfo'
import { setTitle } from '@/lib/shop'
import { SwatchButton } from '@/components/ui/Swatch'
import { lp, useLang } from '@/lib/useLang'
import type { ProductTile as Tile } from '@/lib/types'
import { TileImage } from './TileImage'
import { useInlineColor } from '@/lib/useInlineColor'

const SIZES = '(min-width: 1024px) 30vw, (min-width: 375px) 46vw, 92vw'

/** Grid tile (spec §7.3, §9.1): image on a soft tile → centred name → finish dots. */
export function ProductTile({ product: originalProduct, priority = false }: { product: Tile; priority?: boolean }) {
  const color = useInlineColor(originalProduct.slug)
  const product = color.selected?.product ?? originalProduct
  const finish = color.selected?.finish ?? product.default_finish
  const variants = product.color_variants?.length ? product.color_variants : product.finishes.map((finish) => ({ slug: product.slug, finish }))
  const selectedPhoto = color.selected?.product.images_by_finish[finish ?? '']?.[0] ?? color.selected?.product.images[0] ?? product.image
  const lang = useLang()
  const image = studioImage(selectedPhoto)
  const presentation = stageAttributes(product, selectedPhoto)
  return (
    <article className="catalog-product-card catalog-reference-card group block" aria-busy={color.busy}>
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
      <CatalogCardInfo product={product} title={product.is_full_set ? setTitle(product, lang) : product.name} to={lp(lang, `/products/${product.slug}${finish ? `?finish=${encodeURIComponent(finish)}` : ''}`)}>
        {variants.length > 0 && <div className="catalog-info-swatches" role="group" aria-label={lang === 'ar' ? 'الألوان المتاحة' : 'Available colors'}>
          {variants.map((variant) => <SwatchButton key={`${variant.slug}:${variant.finish.slug}`} finish={variant.finish} selected={variant.slug === product.slug && variant.finish.slug === finish} onSelect={() => { void color.select(variant.slug, variant.finish.slug) }} />)}
        </div>}
      </CatalogCardInfo>
      {color.error && <small role="alert">{lang === 'ar' ? 'تعذر تحميل اللون، حاولي مرة أخرى.' : 'Unable to load color. Please retry.'}</small>}
    </article>
  )
}
