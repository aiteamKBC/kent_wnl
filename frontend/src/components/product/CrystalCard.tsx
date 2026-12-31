import { ArrowLeft, ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Price } from '@/components/home/ShopBits'
import type { CrystalProduct } from '@/lib/crystal'
import { lp, useLang } from '@/lib/useLang'
import { CrystalCardMedia } from './CrystalCardMedia'
import '@/styles/crystal-card-reference.css'

/** The same card on the homepage and the complete crystal listing. */
export function CrystalCard({ product }: { product: CrystalProduct }) {
  const lang = useLang()
  const ar = lang === 'ar'
  const Arrow = ar ? ArrowLeft : ArrowRight
  return (
    <Link className="kc-card kc-reference-card" to={lp(lang, `/crystal/${product.slug}`)}>
      <CrystalCardMedia source={product.cover} alt={product.name[lang]} />
      <div className="kc-card-body">
        <h3 title={product.name[lang]}>{product.name[lang]}</h3>
        <div className="kc-reference-meta">
          <span className={`kc-reference-color kc-reference-${product.color}`}>
            <i aria-hidden="true" />
            {product.color === 'gold' ? (ar ? 'ذهبي' : 'Gold') : (ar ? 'فضي' : 'Silver')}
          </span>
          {product.show_price !== false && <Price value={product.price} note={false} />}
        </div>
        <span className="kc-reference-link">
          {ar ? 'اكتشف التفاصيل' : 'Discover the details'}
          <Arrow size={18} aria-hidden="true" />
        </span>
      </div>
    </Link>
  )
}
