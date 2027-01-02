import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

function setup() {
  const consent = { consent: null }
  const storage = () => {
    const map = new Map()
    return { getItem: k => map.get(k), setItem: (k,v) => map.set(k,v), removeItem: k => map.delete(k) }
  }
  const queue = []
  const context = { window: { dataLayer: queue }, exports: {}, sessionStorage: storage(), localStorage: storage(),
    require: () => ({ useConsent: { getState: () => consent } }) }
  const source = readFileSync(new URL('../src/lib/commerceEvents.ts', import.meta.url), 'utf8')
  runInNewContext(ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText, context)
  return { ...context.exports, queue, consent }
}

test('cart measurement requires consent and excludes engraving and quotes', () => {
  const { cartEvent, queue, consent } = setup()
  const line = { slug: 'trust', unitPrice: 20, qty: 2, personalization: { line1: 'secret' } }
  cartEvent('add_to_cart', [line])
  consent.consent = 'necessary'
  cartEvent('begin_checkout', [line])
  consent.consent = 'all'
  cartEvent('begin_checkout', [{ ...line, unitPrice: null }])
  assert.equal(queue.length, 0)
  cartEvent('add_to_cart', [line])
  assert.equal(queue.at(-1).ecommerce.value, 40)
  assert.ok(!JSON.stringify(queue).includes('secret'))
})

test('purchase requires this checkout, confirmed card payment or COD, and cannot repeat', () => {
  const { markCheckout, completedOrder, consent, queue } = setup()
  consent.consent = 'all'
  const order = { reference: 'one', payment_method: 'PAYMOB', payment_status: 'PAID', subtotal: '20',
    shipping_fee: '10', items: [{ product_slug: 'trust', qty: 1, unit_price: '20' }], token: 'secret' }
  completedOrder(order)
  markCheckout('one')
  for (const payment_status of ['PENDING', 'FAILED', 'REFUNDED']) completedOrder({ ...order, payment_status })
  completedOrder({ ...order, fulfillment_status: 'CANCELLED' })
  completedOrder({ ...order, payment_review_required: true })
  assert.equal(queue.length, 0)
  completedOrder(order)
  completedOrder(order)
  assert.equal(queue.filter(e => e.event === 'purchase').length, 1)
  assert.ok(!JSON.stringify(queue).includes('secret'))
  markCheckout('two')
  completedOrder({ ...order, reference: 'two', payment_method: 'COD', payment_status: 'PENDING' })
  assert.equal(queue.filter(e => e.event === 'purchase').length, 2)
})
