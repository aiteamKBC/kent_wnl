import { BackButton } from '@/components/layout/BackButton'
import { useQuote } from '@/stores/quote'
import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { Box } from 'lucide-react'
import { Helmet } from 'react-helmet-async'
import { useCrystalProducts, type CrystalProduct } from '@/lib/crystal'
import { CrystalCardMedia } from '@/components/product/CrystalCardMedia'
import { crystalPresentationImages } from '@/lib/crystalPresentation'
import { useLang } from '@/lib/useLang'
import NotFoundPage from '@/pages/NotFoundPage'
import '@/styles/crystal.css'

function CrystalDetail({ product }: { product: CrystalProduct }) {
  const openQuote = useQuote((state) => state.openQuote)
  const lang = useLang()
  const tr = (ar: string, en: string) => lang === 'ar' ? ar : en
  const images = crystalPresentationImages(product.cover, product.images)
  const [selected, setSelected] = useState(product.cover)
  return (
    <div className="kc-page container-k">
      <Helmet>
        <title>{product.seo?.title[lang] || product.name[lang]} | Kent</title>
        <meta name="description" content={product.seo?.description[lang] || product.description[lang]} />
      </Helmet>
      <BackButton sticky fallback="/crystal" label={tr('رجوع لكل قطع الكريستال', 'Back to all crystal pieces')} />
      <div className="kc-detail">
        <section className="kc-detail-copy">
          <span className={`kc-color-tag kc-${product.color}`}>{product.color === 'gold' ? tr('ذهبي', 'Gold') : tr('فضي', 'Silver')}</span>
          <h1>{product.name[lang]}</h1>
          <p>{product.description[lang]}</p>
          <dl className="kc-specifications">
            {([
              [tr('الأبعاد والمقاسات', 'Dimensions'), product.dimensions?.[lang]],
              [tr('الخامات', 'Materials'), product.materials?.[lang]],
              [tr('العناية بالقطعة', 'Care'), product.care?.[lang]],
            ] as const).filter(([, value]) => value).map(([label, value]) => (
              <div key={label}><dt>{label}</dt><dd>{value}</dd></div>
            ))}
          </dl>
          <p className="kc-availability" role="status">
            {product.in_stock === false
              ? tr('غير متوفر حاليًا — يمكنك الاستفسار عن موعد توفره', 'Currently out of stock — enquire about availability')
              : product.stock_left != null
                ? tr('متوفر في المخزون', 'In stock')
                : tr('متاح حسب الطلب', 'Available on request')}
          </p>
          <div className="kc-price"><span>{tr('السعر', 'Price')}</span><strong>{product.price === null ? tr('السعر عند الطلب', 'Price on request') : `${product.price.toLocaleString(lang)} ${tr('ج.م.', 'EGP')}`}</strong></div>
          <div className="set-detail-actions" aria-describedby="crystal-actions-note">
            <button type="button" className="k-btn k-btn-primary" onClick={() => openQuote({
              subject: product.name[lang],
              requestDetails: { crystal_slug: product.slug, crystal_name: product.name[lang] },
              quantity: 1,
            })}>
              {tr('اطلب عرض سعر', 'Request a price quote')}
            </button>
            <button type="button" className="k-btn k-btn-outline" disabled>
              <Box size={18} aria-hidden="true" />{tr('شاهد القطعة 3D', 'View piece in 3D')}
            </button>
            <p id="crystal-actions-note" className="set-detail-buy-note">
              {tr('اطلب عرض سعر لتأكيد السعر والتوفر قبل الشراء. العرض ثلاثي الأبعاد يتاح عند إضافة ملف القطعة.', 'Request a quote to confirm price and availability before purchase. 3D viewing will be available once the model is added.')}
            </p>
          </div>
        </section>
        <section className="kc-gallery" aria-label={tr('صور القطعة', 'Product photos')}>
          <CrystalCardMedia className="kc-detail-image" source={images.includes(selected) ? selected : images[0] ?? product.cover} alt={product.name[lang]} loading="eager" />
          {images.length > 1 && <div className="kc-thumbnails">
            {images.map((src, i) => <button type="button" key={src} aria-pressed={selected === src} aria-label={`${tr('صورة', 'Image')} ${i + 1}`} onClick={() => setSelected(src)}><img src={src} alt="" loading="lazy" /></button>)}
          </div>}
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
