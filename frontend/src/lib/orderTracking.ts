export type Fulfillment =
  'NEW' | 'PROCESSING' | 'SHIPPED' | 'IN_TRANSIT' | 'DELIVERED' | 'CANCELLED'

export const ORDER_STEPS: Exclude<Fulfillment, 'CANCELLED'>[] = [
  'NEW',
  'PROCESSING',
  'SHIPPED',
  'IN_TRANSIT',
  'DELIVERED',
]

export const ORDER_LABELS: Record<Fulfillment, { ar: string; en: string }> = {
  NEW: { ar: 'تم استلام الطلب', en: 'Order received' },
  PROCESSING: { ar: 'قيد التجهيز', en: 'Being prepared' },
  SHIPPED: { ar: 'استلمته شركة الشحن', en: 'With the courier' },
  IN_TRANSIT: { ar: 'في الطريق إليك', en: 'Out for delivery' },
  DELIVERED: { ar: 'تم التسليم', en: 'Delivered' },
  CANCELLED: { ar: 'ملغي', en: 'Cancelled' },
}

export function orderStatusPath(reference: string, token: string) {
  return `orders/${encodeURIComponent(reference)}/status/?token=${encodeURIComponent(token)}`
}

export function orderDetailsPath(reference: string, token: string) {
  return `/checkout/result?ref=${encodeURIComponent(reference)}&token=${encodeURIComponent(token)}`
}
