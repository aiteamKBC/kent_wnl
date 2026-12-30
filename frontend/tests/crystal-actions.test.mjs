import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const source = ts.transpileModule(readFileSync(new URL('../src/pages/CrystalDetailPage.tsx', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX } }).outputText

function page(overrides = {}) {
  const product = { slug: 'crystal', name: { en: 'Crystal' }, description: { en: '' }, color: 'gold',
    cover: 'cover.jpg', images: ['cover.jpg'], price: null, ...overrides }
  const state = [], calls = []
  let cursor = 0
  const jsx = (type, props) => ({ type, props })
  const mocks = {
    "@/components/product/ActionGate": { ActionGate: "ActionGate", useProductAction: () => true },
    'react/jsx-runtime': { jsx, jsxs: jsx },
    react: { useState: initial => {
      const i = cursor++
      if (!(i in state)) state[i] = initial
      return [state[i], v => { state[i] = v }]
    } },
    'react-router-dom': { useParams: () => ({ slug: product.slug }), useNavigate: () => url => calls.push(url) },
    '@/lib/useLang': { useLang: () => 'en' },
    '@/lib/crystal': { useCrystalProducts: () => ({ data: [product] }) },
    '@/lib/crystalPresentation': { crystalPresentationImages: () => product.images },
    '@/stores/quote': { useQuote: () => () => {} },
    '@/stores/cart': { useCart: select => select({ buyNow: line => calls.push(line) }) },
    '@/lib/useCartToggle': { useCartToggle: line => ({ inCart: false, toggle: () => calls.push(line) }) },
  }
  const context = { exports: {}, require: name => mocks[name] ?? new Proxy({}, { get: (_, key) => key }) }
  runInNewContext(source, context)
  const render = () => {
    cursor = 0
    const nodes = []
    const walk = node => {
      if (Array.isArray(node)) return node.forEach(walk)
      if (!node || typeof node !== 'object') return
      nodes.push(node)
      walk(node.props?.children)
    }
    const root = context.exports.default()
    walk(root.type(root.props))
    return nodes
  }
  return { render, calls }
}

test('unpriced crystal opens checkout with its actual selection and no invented price', () => {
  const { render, calls } = page()
  const nodes = render()
  const buy = nodes.find(n => n.props?.className?.includes('set-detail-buy') && n.type === 'button')
  assert.equal(buy.props.disabled, false)
  buy.props.onClick()
  assert.equal(calls[1], '/en/checkout')
  nodes.find(n => n.props?.className?.includes('set-detail-cart')).props.onClick()
  assert.equal(calls[0].kind, 'crystal')
  assert.equal(calls[0].unitPrice, null)
  assert.equal(calls[0].purchasable, false)
  assert.equal(nodes.find(n => n.props?.children?.includes?.('View piece in 3D')).props.disabled, true)
  assert.equal(nodes.some(n => n.props?.className?.includes('set-detail-personalize')), false)
})

test('out-of-stock crystal cannot start checkout', () => {
  const { render, calls } = page({ in_stock: false })
  const buy = render().find(n => n.props?.className?.includes('set-detail-buy') && n.type === 'button')
  assert.equal(buy.props.disabled, true)
  buy.props.onClick()
  assert.equal(calls.length, 0)
})

test('priced crystal buys and uploaded model opens with photo fallback', () => {
  const { render, calls } = page({ price: 200, is_purchasable: true, in_stock: true, model_3d: 'piece.glb' })
  let nodes = render()
  const buy = nodes.find(n => n.props?.className?.includes('set-detail-buy') && n.type === 'button')
  assert.equal(buy.props.disabled, false)
  buy.props.onClick()
  assert.equal(calls[0].purchasable, true)
  assert.equal(calls[1], '/en/checkout')
  nodes.find(n => n.props?.children?.includes?.('View piece in 3D')).props.onClick()
  nodes = render()
  const viewer = nodes.find(n => n.type === 'ModelViewer3D')
  assert.equal(viewer.props.product.model_3d, 'piece.glb')
  viewer.props.onFail()
  nodes = render()
  assert.ok(nodes.find(n => n.type === 'CrystalCardMedia'))
  assert.ok(nodes.find(n => n.props?.role === 'status' && typeof n.props.children === 'string' && n.props.children.includes('Unable to load')))
})
