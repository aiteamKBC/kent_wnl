import { CatalogImage } from '@/components/product/CatalogImage'
import { CommerceCrystalMedia } from '@/components/product/CommerceCrystalMedia'
import { backdropAttributes } from '@/lib/productPresentation'
import { studioImageUrl } from '@/lib/studioImages'
import { BackButton } from '@/components/layout/BackButton'
import { Info, ShoppingBag, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { ButtonLink } from '@/components/ui/Button'
import { QtyStepper } from '@/components/ui/QtyStepper'
import { formatPrice } from '@/lib/format'
import { useSettings } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { designSummary } from '@/lib/nameplate'
import { cartSubtotal, cartCanCheckout, cartProductPath, useCart } from '@/stores/cart'
import { useLocalizedCartLines } from '@/lib/useLocalizedCartLines'

/** Cart page from the approved design (spec §9.9). Egypt only; totals are confirmed at checkout. */
export default function CartPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { lines, setQty, remove } = useCart()
  const displayLines = useLocalizedCartLines(lines)
  const { data: settings } = useSettings()
  const subtotal = cartSubtotal(lines)
  const threshold = settings?.site.free_shipping_threshold ?? 0
  const price = (v: number | null) => <span className="num">{v == null ? tr('السعر عند الطلب', 'Price on request') : formatPrice(v, lang)}</span>

  return (
    <div className="cart-page container-k">
      <div className="flex items-center justify-between gap-4 mb-9">
        <h1 className="page-title rule-title" style={{ marginBottom: 0 }}>
          {tr('سلة المشتريات', 'Shopping cart')}
        </h1>
        <BackButton />
      </div>

      {lines.length === 0 ? (
        <div className="cart-empty">
          <ShoppingBag size={42} strokeWidth={1} aria-hidden="true" />
          <h2>{tr('سلة المشتريات فارغة', 'Your cart is empty')}</h2>
          <p>
            {tr(
              'تصفحوا القطع المتاحة للشراء المباشر، أو اطلبوا عرض سعر لأي مجموعة.',
              'Browse the pieces available to buy directly, or request a quote for any collection.',
            )}
          </p>
          <ButtonLink to={lp(lang, '/products')}>{tr('تصفح القطع', 'Browse pieces')}</ButtonLink>
        </div>
      ) : (
        <div className="cart-layout">
          <ul className="cart-lines" aria-label={tr('القطع في السلة', 'Items in your cart')}>
            {displayLines.map((line) => (
              <li key={line.key} className="cart-line">
                <Link to={lp(lang, cartProductPath(line))} className="cart-line-image tile" {...backdropAttributes(line.image)}>
                  {line.image && (
                    line.kind === 'crystal' ? <CommerceCrystalMedia source={line.image} /> :
                    <CatalogImage className="tile-img" src={studioImageUrl(line.image)} alt="" loading="lazy" />
                  )}
                </Link>
                <div className="cart-line-info">
                  {line.personalization && (
                    <p className="text-gold-text">{designSummary(line.personalization, lang)}</p>
                  )}
                  <Link to={lp(lang, cartProductPath(line))} className="cart-line-name">
                    {line.name}
                  </Link>
                  {line.finish && (
                    <p className="cart-line-finish">
                      <span>
                        {tr('التشطيب:', 'Finish:')} {line.finish.name}
                      </span>
                      <span
                        className="cart-swatch"
                        style={{ background: line.finish.hex }}
                        aria-hidden="true"
                      />
                    </p>
                  )}
                </div>
                <div className="cart-line-qty">
                  <span className="cart-col-label">{tr('الكمية', 'Quantity')}</span>
                  <QtyStepper
                    value={line.qty}
                    onChange={(q) => setQty(line.key, q)}
                    label={`${tr('الكمية', 'Quantity')} — ${line.name}`}
                  />
                  <button type="button" className="cart-remove" onClick={() => remove(line.key)}>
                    <Trash2 size={17} strokeWidth={1.4} aria-hidden="true" />
                    {tr('إزالة', 'Remove')}
                    <span className="sr-only"> {line.name}</span>
                  </button>
                </div>
                <div className="cart-line-money">
                  <span className="cart-col-label">{tr('السعر', 'Price')}</span>
                  {price(line.unitPrice)}
                </div>
                <div className="cart-line-money">
                  <span className="cart-col-label">{tr('الإجمالي', 'Total')}</span>
                  {price(line.unitPrice == null ? null : line.unitPrice * line.qty)}
                </div>
              </li>
            ))}
          </ul>

          <aside className="cart-summary" aria-labelledby="cart-summary-title">
            <h2 id="cart-summary-title">{tr('ملخص الطلب', 'Order summary')}</h2>
            <dl>
              <div>
                <dt>{tr('إجمالي المنتجات', 'Items')}</dt>
                <dd>{price(subtotal)}</dd>
              </div>
              <div>
                <dt>
                  {tr('رسوم الشحن', 'Shipping')}
                  <small>
                    {tr('تُحسب رسوم الشحن حسب المحافظة', 'Calculated by governorate at checkout')}
                  </small>
                </dt>
                <dd className="text-fg-muted">{tr('عند إتمام الشراء', 'At checkout')}</dd>
              </div>
              <div className="cart-summary-total">
                <dt>{tr('الإجمالي', 'Total')}</dt>
                <dd>{price(subtotal)}</dd>
              </div>
            </dl>
            {subtotal !== null && cartCanCheckout(lines) && threshold > 0 && (
              <div className="free-shipping">
                <p>
                  {subtotal >= threshold
                    ? tr('طلبكم مؤهل للشحن المجاني.', 'Your order ships free.')
                    : tr(
                        `أضيفوا ${formatPrice(threshold - subtotal, lang)} للحصول على شحن مجاني.`,
                        `Add ${formatPrice(threshold - subtotal, lang)} for free shipping.`,
                      )}
                </p>
                <span className="free-shipping-bar" aria-hidden="true">
                  <span style={{ width: `${Math.min(100, (subtotal / threshold) * 100)}%` }} />
                </span>
              </div>
            )}
            {!cartCanCheckout(lines) && <p className="cart-note" role="status">{tr('تم حفظ اختياراتك في السلة. يلزم تأكيد أسعار وإتاحة شراء كل القطع قبل إتمام الطلب.', 'Your selections are saved. Prices and purchase availability must be confirmed for every item before checkout.')}</p>}
            {cartCanCheckout(lines) ? <ButtonLink to={lp(lang, '/checkout')} className="w-full">
              {tr('إتمام الشراء', 'Checkout')}
            </ButtonLink> : <button type="button" className="k-btn k-btn-primary w-full" disabled>{tr('إتمام الشراء — في انتظار التأكيد', 'Checkout — awaiting confirmation')}</button>}
            <ButtonLink variant="secondary" to={lp(lang, '/products')} className="w-full">
              {tr('متابعة التصفح', 'Continue browsing')}
            </ButtonLink>
            <p className="cart-note">
              <Info size={18} strokeWidth={1.4} aria-hidden="true" />
              {tr(
                'الشراء المباشر متاح داخل مصر، وللطلبات خارج مصر يُرجى طلب عرض سعر.',
                'Direct purchase is available within Egypt. For orders outside Egypt, please request a quote.',
              )}
            </p>
          </aside>
        </div>
      )}
    </div>
  )
}
