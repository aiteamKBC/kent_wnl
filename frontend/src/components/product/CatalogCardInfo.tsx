import type { ReactNode } from 'react'
import { ArrowLeft, ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Availability, Price } from '@/components/home/ShopBits'
import type { ProductTile } from '@/lib/types'
import { formatPrice } from '@/lib/format'
import { useLang } from '@/lib/useLang'

/** Shared card hierarchy; all values come from the currently selected variant. */
export function CatalogCardInfo({ product, title, to, children }: {
  product: ProductTile
  title: string
  to: string
  children?: ReactNode
}) {
  const lang = useLang()
  const ar = lang === 'ar'
  const Arrow = ar ? ArrowLeft : ArrowRight
  const detail = product.subtitle || (product.piece_count
    ? `${product.piece_count} ${ar ? 'قطعة' : 'pieces'}`
    : product.is_full_set ? '' : product.collection.name)
  return <div className="catalog-info">
    <div className="catalog-info-top">
      <h3 title={title}><Link to={to}>{title}</Link></h3>
      <div className="catalog-info-price">
        {product.compare_at_price != null && product.price != null && product.compare_at_price > product.price &&
          <del>{formatPrice(product.compare_at_price, lang)}</del>}
        <Price value={product.price} note={false} />
      </div>
    </div>
    <div className="catalog-info-bottom">
      <div className="catalog-info-detail">
        {detail && <span>{detail}</span>}
        <Availability inStock={product.in_stock !== false} stockLeft={product.stock_left} className="is-plain" />
      </div>
      <div className="catalog-info-colors">{children}</div>
    </div>
    <Link className="catalog-info-link" to={to}>
      {product.is_full_set ? (ar ? 'اكتشف الطقم' : 'Discover the set') : (ar ? 'تفاصيل القطعة' : 'Piece details')}
      <Arrow size={16} aria-hidden="true" />
    </Link>
  </div>
}
