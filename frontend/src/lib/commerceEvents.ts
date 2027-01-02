import { useConsent } from '@/stores/consent'
import type { CartLine } from '@/stores/cart'

// Consent-gated data layer only. Never forward delivery fields, URLs or engraving text.
type Item = { item_id: string; quantity: number; price: number }
type Sale = {
  reference: string
  payment_method: string
  payment_status: string
  fulfillment_status: string
  payment_review_required?: boolean
  subtotal: string
  shipping_fee: string
  items: { product_slug: string; qty: number; unit_price: string }[]
}

function emit(event: string, items: Item[], extra: Record<string, number | string> = {}) {
  if (useConsent.getState().consent !== 'all' || !items.length) return false
  if (items.some(i => !i.item_id || !Number.isFinite(i.price) || i.price < 0 || i.quantity <= 0)) return false
  const w = window as Window & { dataLayer?: unknown[] }
  try {
    const queue = (w.dataLayer ??= [])
    const value = items.reduce((sum, i) => sum + i.quantity * i.price, 0)
    queue.push({ ecommerce: null })
    queue.push({ event, ecommerce: { currency: 'EGP', value: Number(value.toFixed(2)), items, ...extra } })
    return true
  } catch { return false }
}

export function cartEvent(event: 'add_to_cart' | 'begin_checkout', lines: CartLine[]) {
  if (lines.some(l => l.unitPrice == null || l.purchasable === false)) return
  emit(event, lines.map(l => ({ item_id: l.slug, quantity: l.qty, price: Number(l.unitPrice) })))
}

export function markCheckout(reference: string) {
  if (useConsent.getState().consent !== 'all') return
  try { sessionStorage.setItem('wnl:pending:' + reference, '1') } catch { /* optional */ }
}

export function completedOrder(order: Sale) {
  if (useConsent.getState().consent !== 'all' || !order.reference || order.payment_review_required ||
      order.fulfillment_status === 'CANCELLED' || ['FAILED', 'REFUNDED'].includes(order.payment_status) ||
      (order.payment_method !== 'COD' && order.payment_status !== 'PAID')) return
  try {
    const key = 'wnl:sale:' + order.reference
    const pending = 'wnl:pending:' + order.reference
    if (!sessionStorage.getItem(pending) || localStorage.getItem(key)) return
    const items = order.items.map(i => ({ item_id: i.product_slug, quantity: i.qty, price: Number(i.unit_price) }))
    if (emit('purchase', items, {
      transaction_id: order.reference, shipping: Number(order.shipping_fee), value: Number(order.subtotal),
    })) {
      sessionStorage.removeItem(pending)
      localStorage.setItem(key, '1')
    }
  } catch { /* Storage restrictions must not affect the order screen. */ }
}
