import { BackButton } from '@/components/layout/BackButton'
import { Box, CreditCard, Gift, Lock, ShieldCheck, ShoppingCart, Trash2 } from 'lucide-react'
import { useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useParams, useNavigate, useSearchParams } from 'react-router-dom'
import { Availability } from '@/components/home/ShopBits'
import { cartLineFor } from '@/lib/shop'
import { useCartToggle } from '@/lib/useCartToggle'
import { FinishPicker } from '@/components/product/FinishPicker'
import { ProductGallery } from '@/components/product/ProductGallery'
import { ProductMedia, type MediaView } from '@/components/product/ProductMedia'
import { TryOnDeskButton } from '@/components/product/TryOnDesk'
import { ProductGrid } from '@/components/product/ProductGrid'
import { SetDetail } from '@/components/product/SetDetail'
import { AccordionItem } from '@/components/ui/Accordion'
import { ErrorState } from '@/components/ui/States'
import { ApiError } from '@/lib/api'
import { useProduct } from '@/lib/queries'
import { useInlineColor } from '@/lib/useInlineColor'
import { lp, useLang } from '@/lib/useLang'
import { QtyStepper } from '@/components/ui/QtyStepper'
import { useCart } from '@/stores/cart'
import NotFoundPage from './NotFoundPage'

/** Product detail (spec §9.4). */
export default function ProductDetailPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { slug } = useParams()
  const { t } = useTranslation()
  const lang = useLang()
  const { data: originalProduct, isError, error, refetch } = useProduct(slug)
  const color = useInlineColor(slug)
  const product = color.selected?.product ?? originalProduct
  const colorKey = `${slug}:${searchParams.get('finish') ?? ''}`
  const [choice, setChoice] = useState<{ key: string; finish: string | null } | null>(null)
  const picked = choice?.key === colorKey ? choice.finish : null
  const setPicked = (finish: string | null) => setChoice({ key: colorKey, finish })
  const [qty, setQty] = useState(1)
  const buyNow = useCart((s) => s.buyNow)
  // "View in 3D" in the side panel switches the media to the 3D viewer and brings it into view.
  const [mediaView, setMediaView] = useState<MediaView>('photos')
  const [mediaAttempt, setMediaAttempt] = useState(0)
  const mediaRef = useRef<HTMLDivElement>(null)
  const show3d = () => {
    setMediaAttempt((attempt) => attempt + 1)
    setMediaView('3d')
    const el = mediaRef.current
    if (!el) return
    const header = document.querySelector('header')?.getBoundingClientRect().bottom ?? 0
    const top = el.getBoundingClientRect().top - Math.max(header, 0) - 16
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    window.scrollTo({ top: window.scrollY + top, behavior: reduce ? 'auto' : 'smooth' })
  }

  // The visitor's pick if this product offers it, else the product's default finish.
  const finish =
    picked && product?.finishes.some((f) => f.slug === picked)
      ? picked
      : color.selected?.finish ?? (product?.finishes.some((f) => f.slug === searchParams.get('finish'))
        ? searchParams.get('finish')
        : (product?.default_finish ?? product?.finishes[0]?.slug ?? null))

  const images = useMemo(() => {
    if (!product) return []
    const byFinish = finish ? product.images_by_finish[finish] : undefined
    return byFinish?.length ? byFinish : product.images
  }, [product, finish])

  // The line “add to cart” puts in the cart; once it is there the button removes it.
  const selected = product?.finishes.find((f) => f.slug === finish)
  const cart = useCartToggle(
    product && product.price !== null
      ? {
          slug: product.slug,
          name: product.name,
          collection: product.collection.name,
          finish: selected
            ? { slug: selected.slug, name: selected.name, hex: selected.swatch_hex }
            : null,
          image: images[0]?.renditions.thumb ?? images[0]?.src ?? null,
          unitPrice: product.price,
        }
      : null,
  )

  if (isError && error instanceof ApiError && error.status === 404) return <NotFoundPage />
  if (isError)
    return (
      <div className="container-k section pt-40">
        <BackButton />
        <ErrorState onRetry={() => refetch()} />
      </div>
    )
  if (!product) return <div className="container-k min-h-screen pt-28 lg:pt-32" aria-busy="true"><BackButton fallback="/products" /></div>

  const selectedFinish = product.finishes.find((f) => f.slug === finish)
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const line = product.in_stock !== false ? cartLineFor(product, finish) : null

  // Complete desk sets have their own layout (design 22): the set, then its pieces.
  if (product.is_full_set)
    return (
      <>
        <SetDetail key={product.slug} product={product} />
      </>
    )

  return (
    <>
      <div className="product-editorial container-k pt-28 lg:pt-32">
        <BackButton sticky fallback="/products" label={tr('رجوع لكل القطع', 'Back to all pieces')} />
        <nav aria-label={t('product.breadcrumb')} className="text-sm text-fg-muted">
          <ol className="flex flex-wrap items-center gap-2">
            <li>
              <Link to={lp(lang)} className="hover:text-fg">
                {t('nav.home')}
              </Link>
            </li>
            <li aria-hidden="true">/</li>
            <li>
              <Link
                to={lp(lang, `/collections/${product.collection.slug}`)}
                className="hover:text-fg"
              >
                {product.collection.name}
              </Link>
            </li>
            <li aria-hidden="true">/</li>
            <li aria-current="page" className="text-fg">
              {product.name}
            </li>
          </ol>
        </nav>

        <div className="mt-8 grid gap-12 pb-20 lg:grid-cols-12 lg:gap-16 lg:pb-28">
          <div className="lg:col-span-7" ref={mediaRef}>
            <ProductMedia
              key={`${product.slug}-${mediaAttempt}`}
              product={product}
              finish={selectedFinish ?? null}
              images={images}
              view={mediaView}
              onViewChange={setMediaView}
              gallery={
                <ProductGallery
                  key={`${product.slug}:${finish ?? 'all'}`}
                  images={images}
                  name={product.name}
                />
              }
            />
          </div>

          <div className="lg:col-span-5">
            <div className="lg:sticky lg:top-28">
              <Link
                to={lp(lang, `/collections/${product.collection.slug}`)}
                className="t-eyebrow text-gold-text hover:text-gold-soft"
              >
                {product.collection.name}
              </Link>
              <h1 className="t-h1 mt-3">{product.name}</h1>
              {product.short_description && (
                <p className="mt-5 text-fg-muted">{product.short_description}</p>
              )}

              <div className="mt-8">
                <Availability inStock={product.in_stock !== false} stockLeft={product.stock_left} />
                {product.color_variants && product.color_variants.length > 1 ? (
                  <div className="flex flex-wrap gap-3" aria-label={tr('الألوان المتاحة', 'Available colors')}>
                    {product.color_variants.map((variant) => (
                      <button type="button" key={`${variant.slug}:${variant.finish.slug}`}
                        onClick={() => { setChoice(null); setMediaView('photos'); void color.select(variant.slug, variant.finish.slug) }}
                        className="k-btn k-btn-outline"
                        aria-pressed={variant.slug === product.slug && variant.finish.slug === finish}>
                        <i className="h-5 w-5 rounded-full border" style={{ background: variant.finish.swatch_hex }} />
                        {variant.finish.name}
                      </button>
                    ))}
                  </div>
                ) : <FinishPicker finishes={product.finishes} value={finish} onChange={setPicked} />}
                {color.busy && <small role="status">{tr('جارٍ تحديث لون القطعة…', 'Updating piece color…')}</small>}
                {color.error && <small role="alert">{tr('تعذر تحميل اللون. اضغطي عليه للمحاولة مرة أخرى.', 'Unable to load this color. Select it to retry.')}</small>}
              </div>

              {/* ── Action buttons (matches the set-detail layout) ── */}
              {line && (
                <div className="mt-8 flex items-center gap-3">
                  <span className="text-sm text-fg-muted">
                    {tr('الكمية', 'Quantity')}
                  </span>
                  <QtyStepper value={qty} onChange={setQty} max={product.stock_left ?? 20} />
                </div>
              )}
              <div className="set-detail-actions mt-6">
                <button
                  type="button"
                  className="k-btn k-btn-primary set-detail-buy"
                  disabled={!line || color.busy}
                  onClick={() => {
                    if (!line) return
                    buyNow(line, Math.min(qty, product.stock_left ?? 20))
                    navigate(lp(lang, '/checkout'))
                  }}
                >
                  <CreditCard size={18} strokeWidth={1.5} aria-hidden="true" />
                  {tr('اشترِ الآن', 'Buy now')}
                </button>
                <button
                  type="button"
                  className="k-btn k-btn-outline set-detail-cart"
                  disabled={!line || color.busy}
                  title={!line ? tr('الشراء غير متاح لهذه القطعة حاليًا', 'Purchase is currently unavailable for this item') : undefined}
                  onClick={() => cart.toggle(Math.min(qty, product.stock_left ?? 20))}
                >
                  {cart.inCart ? (
                    <Trash2 size={18} strokeWidth={1.4} aria-hidden="true" />
                  ) : (
                    <ShoppingCart size={18} strokeWidth={1.4} aria-hidden="true" />
                  )}
                  {cart.inCart
                    ? tr('إزالة من السلة', 'Remove from cart')
                    : tr('أضف إلى السلة', 'Add to cart')}
                </button>
                <div className="set-detail-extras">
                  {product.is_personalizable && product.product_type === 'nameplates' ? (
                    <Link
                      className="k-btn k-btn-outline set-detail-personalize"
                      to={lp(
                        lang,
                        `/personalization?${new URLSearchParams({
                          product: product.slug,
                          ...(finish ? { finish } : {}),
                          qty: String(qty),
                        })}`,
                      )}
                    >
                      {tr('خصص قطعتك', 'Personalize')}
                    </Link>
                  ) : (
                    <button type="button" className="k-btn k-btn-outline set-detail-personalize" disabled
                      title={tr('التخصيص غير متاح لهذه القطعة حاليًا', 'Personalization is currently unavailable for this item')}>
                      {tr('خصص قطعتك', 'Personalize')}
                    </button>
                  )}
                  <button
                    type="button"
                    className="k-btn k-btn-outline set-detail-3d"
                    onClick={show3d}
                    disabled={!product.model_3d}
                    title={
                      product.model_3d
                        ? undefined
                        : tr(
                            'النموذج ثلاثي الأبعاد قريبًا',
                            '3D model coming soon',
                          )
                    }
                  >
                    <Box size={18} strokeWidth={1.5} aria-hidden="true" />
                    {tr('شاهد القطعة ثلاثية الأبعاد', 'View in 3D')}
                  </button>
                  <TryOnDeskButton
                    product={product}
                    finish={selectedFinish ?? null}
                    className="k-btn k-btn-outline set-detail-3d"
                  />
                </div>
              </div>

              {!line && product.in_stock !== false && (
                <p className="mt-3 text-sm text-fg-muted">
                  {product.price === null
                    ? tr('السعر عند الطلب. الشراء أونلاين متاح بعد تحديد سعر القطعة.', 'Price on request. Online purchase is available once this piece is priced.')
                    : tr('الشراء أونلاين غير متاح لهذه القطعة حاليًا.', 'Online purchase is currently unavailable for this piece.')}
                </p>
              )}
              {product.description && <p className="mt-10 text-fg-muted">{product.description}</p>}

              <div className="mt-8 border-t border-line">
                {product.materials && (
                  <AccordionItem title={t('product.materials')}>{product.materials}</AccordionItem>
                )}
                {product.dimensions && (
                  <AccordionItem title={t('product.dimensions')}>
                    <span className="num whitespace-pre-line">{product.dimensions}</span>
                  </AccordionItem>
                )}
                {product.care && (
                  <AccordionItem title={t('product.care')}>{product.care}</AccordionItem>
                )}
                <AccordionItem title={t('product.shipping')}>
                  {t('product.shippingBody')}
                </AccordionItem>
              </div>

              <ul className="mt-10 grid grid-cols-3 gap-4 text-center text-xs text-fg-muted">
                {[
                  { Icon: ShieldCheck, label: t('reassure.quality') },
                  { Icon: Gift, label: t('reassure.packaging') },
                  { Icon: Lock, label: t('reassure.discretion') },
                ].map(({ Icon, label }) => (
                  <li key={label} className="flex flex-col items-center gap-3">
                    <Icon size={22} strokeWidth={1.25} className="text-gold" aria-hidden="true" />
                    {label}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </div>

      {(originalProduct?.related ?? product.related).length > 0 && (
        <section
          className="section container-k border-t border-line"
          aria-labelledby="related-title"
        >
          <h2 id="related-title" className="t-h2 mb-12">
            {t('product.related')}
          </h2>
          <ProductGrid products={(originalProduct?.related ?? product.related).slice(0, 3)} />
        </section>
      )}
    </>
  )
}
