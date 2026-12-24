import { CatalogImage } from '@/components/product/CatalogImage'
import { CommerceCrystalMedia } from '@/components/product/CommerceCrystalMedia'
import { X } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { ButtonLink } from '@/components/ui/Button'
import { formatPrice } from '@/lib/format'
import { lp, useLang } from '@/lib/useLang'
import { designSummary } from '@/lib/nameplate'
import { cartSubtotal, cartCanCheckout, cartProductPath, useCart } from '@/stores/cart'
import { useLocalizedCartLines } from '@/lib/useLocalizedCartLines'

/** Slides in from the end side after "Add to cart" (spec §9.9). */
export function CartDrawer() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { lines, drawerOpen, closeDrawer } = useCart()
  const displayLines = useLocalizedCartLines(lines, drawerOpen)
  const panel = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!drawerOpen) return
    const previous = document.activeElement as HTMLElement | null
    panel.current?.focus()
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && closeDrawer()
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('keydown', onKey)
      previous?.focus()
    }
  }, [drawerOpen, closeDrawer])

  if (!drawerOpen) return null
  return (
    <div className="cart-drawer-backdrop" onClick={closeDrawer}>
      <div
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-labelledby="cart-drawer-title"
        tabIndex={-1}
        className="cart-drawer"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-line pb-4">
          <h2 id="cart-drawer-title" className="text-xl font-semibold">
            {tr('أُضيفت إلى السلة', 'Added to your cart')}
          </h2>
          <button
            type="button"
            onClick={closeDrawer}
            aria-label={tr('إغلاق', 'Close')}
            className="kent-modal-close"
          >
            <X size={22} strokeWidth={1.5} />
          </button>
        </div>
        <ul className="checkout-items my-5 flex-1 overflow-y-auto">
          {displayLines.map((l) => (
            <li key={l.key}>
              <div className="tile">
                {l.image && (l.kind === 'crystal' ? <CommerceCrystalMedia source={l.image} /> : <CatalogImage className="tile-img" src={l.image} alt="" />)}
              </div>
              <span>
                <Link to={lp(lang, cartProductPath(l))} onClick={closeDrawer}>
                  <strong>{l.name}</strong>
                </Link>
                <small>
                  {l.finish ? `${l.finish.name} · ` : ''}
                  <span className="num">× {l.qty}</span>
                </small>
                {l.personalization && (
                  <small>{designSummary(l.personalization, lang)}</small>
                )}
              </span>
              <span className="num">{l.unitPrice == null ? tr('السعر عند الطلب', 'Price on request') : formatPrice(l.unitPrice * l.qty, lang)}</span>
            </li>
          ))}
        </ul>
        <p className="flex justify-between border-t border-line pt-4 font-semibold">
          <span>{tr('إجمالي المنتجات', 'Items')}</span>
          <span className="num">{cartSubtotal(lines) == null ? tr('بانتظار تأكيد الأسعار', 'Pending price confirmation') : formatPrice(cartSubtotal(lines)!, lang)}</span>
        </p>
        <div className="mt-5 grid gap-3">
          <ButtonLink to={lp(lang, cartCanCheckout(lines) ? '/checkout' : '/cart')} onClick={closeDrawer}>
            {tr('إتمام الشراء', 'Checkout')}
          </ButtonLink>
          <ButtonLink variant="secondary" to={lp(lang, '/cart')} onClick={closeDrawer}>
            {tr('عرض السلة', 'View cart')}
          </ButtonLink>
        </div>
      </div>
    </div>
  )
}
