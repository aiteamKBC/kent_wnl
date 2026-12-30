import { BackButton } from '@/components/layout/BackButton'
import { CatalogImage } from '@/components/product/CatalogImage'
import { backdropAttributes } from '@/lib/productPresentation'
import { studioImageUrl } from '@/lib/studioImages'
import { useQuery } from '@tanstack/react-query'
import { Check, PackageCheck, RefreshCw } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Helmet } from 'react-helmet-async'
import { apiGet } from '@/lib/api'
import { formatPrice } from '@/lib/format'
import { ORDER_LABELS, ORDER_STEPS, orderDetailsPath, orderStatusPath } from '@/lib/orderTracking'
import { lp, useLang } from '@/lib/useLang'
import { useMyOrders, type RememberedOrder } from '@/stores/orders'
import type { OrderStatus } from './OrderResultPage'
import '@/styles/my-orders.css'

function OrderCard({ saved }: { saved: RememberedOrder }) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const status = useQuery({
    queryKey: ['order-status', saved.reference, saved.token, lang],
    queryFn: () =>
      apiGet<OrderStatus>(orderStatusPath(saved.reference, saved.token), lang, {
        cache: 'no-store',
      }),
    retry: false,
    refetchInterval: (q) =>
      ['DELIVERED', 'CANCELLED'].includes(q.state.data?.fulfillment_status ?? '') ? false : 30000,
  })
  const order = status.data
  const current = ORDER_STEPS.findIndex((step) => step === order?.fulfillment_status)
  return (
    <article className="my-order-card">
      <header>
        <div>
          <span className="my-orders-eyebrow">{tr('رقم الطلب', 'Order reference')}</span>
          <h2 dir="ltr">{saved.reference}</h2>
        </div>
        {order && (
          <span className="my-order-status">
            {ORDER_LABELS[order.fulfillment_status]?.[lang] ?? order.fulfillment_status}
          </span>
        )}
      </header>
      {status.isPending && (
        <p role="status">{tr('جارٍ تحديث حالة الطلب…', 'Checking your order…')}</p>
      )}
      {status.isError && (
        <div role="alert">
          <p>
            {tr(
              'تعذّر تحديث الطلب. جرّب مرة أخرى أو تواصل معنا برقم الطلب.',
              'Unable to update this order. Retry or contact us with its reference.',
            )}
          </p>
          <button
            type="button"
            className="k-btn k-btn-outline"
            onClick={() => void status.refetch()}
            disabled={status.isFetching}
          >
            <RefreshCw size={16} />
            {tr('إعادة المحاولة', 'Retry')}
          </button>
        </div>
      )}
      {order && (
        <>
          <div className="my-order-items">
            {order.items.map((item, i) => (
              <div key={`${item.product_slug}-${i}`}>
                {item.image && <CatalogImage {...backdropAttributes(item.image)} src={studioImageUrl(item.image)} alt="" loading="lazy" />}
                <div>
                  <strong>{item.name}</strong>
                  <p>
                    {tr('الكمية', 'Quantity')}: {item.qty}
                  </p>
                </div>
              </div>
            ))}
          </div>
          {order.fulfillment_status !== 'CANCELLED' && (
            <ol className="my-order-progress" aria-label={tr('مراحل الطلب', 'Order progress')}>
              {ORDER_STEPS.map((step, i) => (
                <li
                  key={step}
                  className={i <= current ? 'is-done' : ''}
                  aria-current={i === current ? 'step' : undefined}
                >
                  <span className="my-order-dot">
                    {i <= current ? <Check size={15} aria-hidden="true" /> : i + 1}
                  </span>
                  <span>{ORDER_LABELS[step][lang]}</span>
                </li>
              ))}
            </ol>
          )}
          {order.fulfillment_status === 'DELIVERED' && (
            <p>
              {tr(
                'نتمنى تكون تجربتك مميزة. شاركنا تقييمك من تفاصيل الطلب.',
                'We hope you enjoyed your purchase. Leave a review in your order details.',
              )}
            </p>
          )}
        </>
      )}
      <footer>
        <div>
          <time dateTime={saved.createdAt}>
            {new Date(saved.createdAt).toLocaleDateString(lang)}
          </time>
          <strong>{formatPrice(Number(order?.total ?? saved.total), lang)}</strong>
        </div>
        <Link
          className="k-btn k-btn-outline"
          to={lp(lang, orderDetailsPath(saved.reference, saved.token))}
        >
          {tr('تفاصيل ومتابعة الطلب', 'Order details & tracking')}
        </Link>
      </footer>
    </article>
  )
}

export default function MyOrdersPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const orders = useMyOrders((s) => s.orders)
  return (
    <section className="my-orders container-k">
      <BackButton fallback="/sets" />
      <Helmet>
        <title>{tr('طلباتي | كنت', 'My orders | Kent')}</title>
        <meta name="robots" content="noindex, nofollow" />
      </Helmet>
      <header className="my-orders-heading">
        <PackageCheck size={34} strokeWidth={1.3} />
        <span className="my-orders-eyebrow">KENT · FINE TOUCH</span>
        <h1>{tr('طلباتي', 'My orders')}</h1>
        <p>
          {tr(
            'من أول التجهيز لحد ما طلبك يوصل لبابك.',
            'Follow your order from preparation to your doorstep.',
          )}
        </p>
      </header>
      <p className="my-orders-note">
        {tr(
          'هنا الطلبات المحفوظة على هذا المتصفح. لو بتستخدم جهازًا آخر، افتح رابط متابعة الطلب الذي وصلك ليظهر هنا.',
          'These are orders saved on this browser. On another device, open your order tracking link to add it here.',
        )}
      </p>
      {orders.length ? (
        <div className="my-orders-list">
          {orders.map((saved) => (
            <OrderCard key={saved.reference} saved={saved} />
          ))}
        </div>
      ) : (
        <section className="my-orders-empty">
          <PackageCheck size={48} strokeWidth={1} />
          <h2>{tr('رحلتك مع كنت لسه بتبدأ', 'Your Kent journey starts here')}</h2>
          <p>
            {tr(
              'بعد تأكيد الشراء، طلبك هيظهر هنا لمتابعة تجهيزه وتوصيله.',
              'After checkout, your order will appear here so you can follow its progress.',
            )}
          </p>
          <Link className="k-btn" to={lp(lang, '/sets')}>
            {tr('اكتشف الأطقم', 'Explore sets')}
          </Link>
        </section>
      )}
    </section>
  )
}
