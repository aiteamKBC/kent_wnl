import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useCrystalProducts, type CrystalProduct } from '@/lib/crystal'
import { lp, useLang } from '@/lib/useLang'
import NotFoundPage from '@/pages/NotFoundPage'
import '@/styles/crystal.css'

function CrystalDetail({ product }: { product: CrystalProduct }) {
  const lang = useLang()
  const tr = (ar: string, en: string) => lang === 'ar' ? ar : en
  const images = [product.cover, ...product.images.filter(src => src !== product.cover)]
  const [selected, setSelected] = useState(product.cover)
  const Arrow = lang === 'ar' ? ChevronRight : ChevronLeft
  return (
    <div className="kc-page container-k">
      <Link className="kc-back" to={lp(lang, '/crystal')}><Arrow size={18} />{tr('كل قطع الكريستال', 'All crystal pieces')}</Link>
      <div className="kc-detail">
        <section className="kc-detail-copy">
          <span className={`kc-color-tag kc-${product.color}`}>{product.color === 'gold' ? tr('ذهبي', 'Gold') : tr('فضي', 'Silver')}</span>
          <h1>{product.name[lang]}</h1>
          <p>{product.description[lang]}</p>
          <div className="kc-price"><span>{tr('السعر', 'Price')}</span><strong>{product.price === null ? tr('السعر عند الطلب', 'Price on request') : `${product.price.toLocaleString(lang)} ${tr('ج.م.', 'EGP')}`}</strong></div>
          <Link className="kc-inquiry" to={lp(lang, '/contact')}>{tr('استفسر عن القطعة', 'Enquire about this piece')}</Link>
        </section>
        <section className="kc-gallery" aria-label={tr('صور القطعة', 'Product photos')}>
          <div className="kc-detail-image"><img src={images.includes(selected) ? selected : product.cover} alt={product.name[lang]} /></div>
          <div className="kc-thumbnails">
            {images.map((src, i) => <button type="button" key={src} aria-pressed={selected === src} aria-label={`${tr('صورة', 'Image')} ${i + 1}`} onClick={() => setSelected(src)}><img src={src} alt="" loading="lazy" /></button>)}
          </div>
        </section>
      </div>
    </div>
  )
}
export default function CrystalDetailPage() {
  const { slug } = useParams()
  const { data: products = [], isPending, isError, refetch } = useCrystalProducts()
  const lang = useLang()
  if (isPending) return <div className="kc-page container-k" role="status">{lang === 'ar' ? 'جارٍ تحميل القطعة…' : 'Loading piece…'}</div>
  if (isError) return <div className="kc-page container-k" role="alert"><button onClick={() => void refetch()}>{lang === 'ar' ? 'تعذر التحميل — إعادة المحاولة' : 'Unable to load — retry'}</button></div>
  const product = products.find(p => p.slug === slug)
  return product ? <CrystalDetail key={product.slug} product={product} /> : <NotFoundPage />
}
