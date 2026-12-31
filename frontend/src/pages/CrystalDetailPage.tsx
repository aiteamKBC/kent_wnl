import { ActionGate, useProductAction } from '@/components/product/ActionGate'
import { ConsumerProtection } from '@/components/order/ConsumerProtection'
import { BackButton } from '@/components/layout/BackButton'
import { useQuote } from '@/stores/quote'
import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Box, CreditCard, ShoppingCart, Trash2 } from 'lucide-react'
import { useCartToggle } from '@/lib/useCartToggle'
import { useCart, type CartLine } from '@/stores/cart'
import { ModelViewer3D } from '@/components/product/ModelViewer3D'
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
  const allow3d = useProductAction("crystals", "model_3d")
  const [show3D, setShow3D] = useState(false)
  const [modelFailed, setModelFailed] = useState(false)
  const navigate = useNavigate()
  const buyNow = useCart((state) => state.buyNow)
  const canBuy = Boolean(product.is_purchasable && product.price !== null && product.in_stock !== false)
  const line: Omit<CartLine, 'key' | 'qty'> = {
    kind: 'crystal', slug: product.slug, name: product.name[lang],
    collection: tr('الكريستال', 'Crystal'), finish: null, image: product.cover,
    unitPrice: product.price, purchasable: canBuy,
  }
  const cart = useCartToggle(line)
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
          <ConsumerProtection />
          <div className="set-detail-actions" aria-describedby="crystal-actions-note">
            <ActionGate group="crystals" action="buy"><button type="button" className="k-btn k-btn-primary set-detail-buy" disabled={product.in_stock === false} onClick={() => {
              if (product.in_stock === false) return
              buyNow(line)
              navigate(`/${lang}/checkout`)
            }}>
              <CreditCard size={18} aria-hidden="true" />{tr('اشترِ الآن', 'Buy now')}
            </button></ActionGate>
            <ActionGate group="crystals" action="cart"><button type="button" className="k-btn k-btn-outline set-detail-cart" onClick={() => cart.toggle()}>
              {cart.inCart ? <Trash2 size={18} aria-hidden="true" /> : <ShoppingCart size={18} aria-hidden="true" />}
              {cart.inCart ? tr('إزالة من السلة', 'Remove from cart') : tr('أضف إلى السلة', 'Add to cart')}
            </button></ActionGate>
            <button type="button" className="k-btn k-btn-primary" onClick={() => openQuote({
              subject: product.name[lang],
              requestDetails: { crystal_slug: product.slug, crystal_name: product.name[lang] },
              quantity: 1,
            })}>
              {tr('اطلب عرض سعر', 'Request a price quote')}
            </button>
            <ActionGate group="crystals" action="model_3d"><button type="button" className="k-btn k-btn-outline" disabled={!product.model_3d} onClick={() => { setModelFailed(false); setShow3D(true) }}>
              <Box size={18} aria-hidden="true" />{tr('شاهد القطعة 3D', 'View piece in 3D')}
            </button></ActionGate>
            <p id="crystal-actions-note" className="set-detail-buy-note">
              {tr('الشراء متاح عند تأكيد السعر والتوفر. عرض 3D يتاح عند إضافة ملف القطعة.', 'Purchase is available when price and availability are confirmed. 3D viewing is available when a model is added.')}
              {modelFailed && <span role="status">{tr('تعذر تحميل العرض ثلاثي الأبعاد؛ يمكنك مشاهدة الصور.', 'Unable to load the 3D model; photos are available.')}</span>}
            </p>
          </div>
        </section>
        <section className="kc-gallery" aria-label={tr('صور القطعة', 'Product photos')}>
          {allow3d && show3D && product.model_3d ? <>
            <ModelViewer3D product={{ name: product.name[lang], model_3d: product.model_3d, dimensions: product.dimensions?.[lang], materials: product.materials?.[lang] }} finish={null} onFail={() => { setModelFailed(true); setShow3D(false) }} />
            <button type="button" className="k-btn k-btn-outline" onClick={() => setShow3D(false)}>{tr('عرض الصور', 'View photos')}</button>
          </> : <CrystalCardMedia className="kc-detail-image" source={images.includes(selected) ? selected : images[0] ?? product.cover} alt={product.name[lang]} loading="eager" />}
          {images.length > 1 && <div className="kc-thumbnails">
            {images.map((src, i) => <button type="button" key={src} aria-pressed={selected === src} aria-label={`${tr('صورة', 'Image')} ${i + 1}`} onClick={() => { setSelected(src); setShow3D(false) }}><img src={src} alt="" loading="lazy" /></button>)}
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
