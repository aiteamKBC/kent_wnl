import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

function render(file, exportName, checkout = false, mutation = {}, emptyCart = false) {
  const lines = [
    { key: 'crystal:clock', kind: 'crystal', slug: 'clock', name: 'Clock', image: '/crystal/covers/gold-watch-cards-thick-pen-3.jpg', unitPrice: null, qty: 1 },
    { key: 'set', slug: 'set', name: 'Set', image: '/products/set.jpg', unitPrice: 9000, qty: 1 },
  ]
  if (checkout) lines[0].unitPrice = 200
  if (emptyCart) lines.length = 0
  const order = {
    reference: 'KO-TEST', payment_method: 'COD', payment_status: 'PENDING', fulfillment_status: 'NEW',
    subtotal: '9200', shipping_fee: '45', total: '9245', created_at: '2026-12-24',
    items: lines.map(line => ({ ...line, product_slug: line.slug, unit_price: String(line.unitPrice), line_total: String(line.unitPrice) })),
  }
  const jsx = (type, props) => ({ type, props })
  const mocks = {
    'react/jsx-runtime': { jsx, jsxs: jsx },
    react: { useEffect: () => {}, useRef: () => ({ current: null }), useState: initial => [typeof initial === 'function' ? initial() : initial, () => {}] },
    'react-router-dom': { Link: 'Link', Navigate: 'Navigate', useNavigate: () => () => {}, useSearchParams: () => [new URLSearchParams('ref=KO-TEST&token=test')] },
    '@tanstack/react-query': { useMutation: () => mutation, useQueryClient: () => ({}), useQuery: options => ({ data: options.queryKey[0] === 'order-status' ? order : [] }) },
    '@/lib/api': { ApiError: class extends Error {}, fieldErrors: () => ({}) },
    '@/lib/assets': { assetUrl: src => src },
    '@/lib/orderTracking': { ORDER_STEPS: ['NEW', 'PROCESSING', 'SHIPPED', 'IN_TRANSIT', 'DELIVERED'] },
    '@/lib/whatsapp': { whatsappLink: () => '' },
    '@/stores/orders': { useMyOrders: () => ({ remember: () => {} }) },
    '@/stores/theme': { useTheme: selector => selector({ theme: 'dark' }) },
    '@/stores/quote': { useQuote: () => () => {} },
    '@/stores/preview': { useDemoLabels: () => false },
    '@/lib/useLang': { useLang: () => 'ar', lp: (_, path) => path },
    '@/lib/queries': { useSettings: () => ({}) },
    '@/lib/useLocalizedCartLines': { useLocalizedCartLines: lines => lines },
    '@/lib/productPresentation': { backdropAttributes: () => ({}) },
    '@/lib/studioImages': { studioImageUrl: src => src },
    '@/lib/format': { formatPrice: String, formatNumber: String, cx: (...classes) => classes.filter(Boolean).join(' ') },
    '@/stores/cart': {
      useCart: selector => selector ? selector({ lines }) : ({ lines, drawerOpen: true }), cartSubtotal: () => checkout ? 9200 : null,
      cartCanCheckout: () => checkout, cartProductPath: line => `/${line.slug}`,
    },
  }
  const ctx = { exports: {}, URLSearchParams, window: { location: { search: '' } }, require: name => mocks[name] ?? new Proxy({}, { get: (_, key) => key }) }
  runInNewContext(ts.transpileModule(readFileSync(new URL(file, import.meta.url), 'utf8'),
    { compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX } }).outputText, ctx)
  const nodes = [], text = []
  function walk(node) {
    if (typeof node === 'string') text.push(node)
    if (Array.isArray(node)) return node.forEach(walk)
    if (!node || typeof node !== 'object') return
    nodes.push(node)
    walk(node.props?.children)
  }
  walk(ctx.exports[exportName]())
  return { nodes, text: text.join(' ') }
}

test('clearing the cart during order completion does not interrupt the result-page handoff', () => {
  const file = '../src/pages/CheckoutPage.tsx'
  for (const mutation of [{ isPending: true }, { isSuccess: true }]) {
    const { nodes } = render(file, 'default', false, mutation, true)
    assert.equal(nodes.some(node => node.type === 'Navigate'), false)
  }
  const { nodes } = render(file, 'default', false, {}, true)
  assert.equal(nodes.find(node => node.type === 'Navigate').props.to, '/cart')
})

for (const [file, name] of [
  ['../src/pages/CartPage.tsx', 'default'],
  ['../src/components/layout/CartDrawer.tsx', 'CartDrawer'],
]) test(`${name}: saved crystals use reviewed media and Arabic price text remains readable`, () => {
  const { nodes, text } = render(file, name)
  assert.equal(nodes.filter(n => n.type === 'CommerceCrystalMedia').length, 1)
  assert.equal(nodes.find(n => n.type === 'CommerceCrystalMedia').props.source, '/crystal/covers/gold-watch-cards-thick-pen-3.jpg')
  assert.equal(nodes.filter(n => n.type === 'CatalogImage').length, 1)
  assert.equal(nodes.find(n => n.type === 'CatalogImage').props.src, '/products/set.jpg')
  assert.ok(text.includes('السعر عند الطلب'))
  assert.doesNotMatch(text, /\?{3}/)
})

for (const file of ['../src/pages/CheckoutPage.tsx', '../src/pages/OrderResultPage.tsx']) {
  test(`${file}: purchase and saved order images retain the crystal scene`, () => {
    const { nodes } = render(file, 'default', true)
    assert.equal(nodes.filter(n => n.type === 'CommerceCrystalMedia').length, 1)
    assert.equal(nodes.find(n => n.type === 'CommerceCrystalMedia').props.source, '/crystal/covers/gold-watch-cards-thick-pen-3.jpg')
    assert.ok(nodes.find(n => n.type === 'CatalogImage' && n.props.src === '/products/set.jpg'))
    assert.equal(nodes.some(n => n.type === 'CatalogImage' && n.props.src.includes('/crystal/covers/')), false)
  })
}
