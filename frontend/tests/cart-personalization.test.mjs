import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'

const require = createRequire(import.meta.url)
const source = ts.transpileModule(
  readFileSync(new URL('../src/stores/cart.ts', import.meta.url), 'utf8'),
  {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  },
).outputText

function store() {
  const saved = new Map()
  const context = {
    exports: {},
    require,
    localStorage: {
      getItem: (key) => saved.get(key) ?? null,
      setItem: (key, value) => saved.set(key, value),
      removeItem: (key) => saved.delete(key),
    },
  }
  runInNewContext(source, context)
  return { ...context.exports, saved }
}
const piece = {
  slug: 'nameplate',
  name: 'Nameplate',
  collection: 'Leyenda',
  finish: null,
  image: null,
  unitPrice: 1800,
}
const engraving = {
  line1: 'Ahmed',
  line2: 'Director',
  style: 'classic',
  base_finish: 'walnut',
  engraving: 'gold',
}

test('unpriced selections persist without a zero total or checkout eligibility', () => {
  const { useCart, cartSubtotal, cartCanCheckout, saved } = store()
  useCart.getState().add({ ...piece, unitPrice: null, purchasable: false }, 2)
  useCart.getState().add({ ...piece, slug: 'priced', unitPrice: 100 })
  assert.equal(useCart.getState().lines.length, 2)
  assert.equal(cartSubtotal(useCart.getState().lines), null)
  assert.equal(cartCanCheckout(useCart.getState().lines), false)
  assert.equal(JSON.parse(saved.get('kent-cart')).state.lines[0].unitPrice, null)
  useCart.getState().remove(useCart.getState().lines[0].key)
  assert.equal(cartCanCheckout(useCart.getState().lines), true)
  assert.equal(cartSubtotal(useCart.getState().lines), 100)
})

test('crystal and catalog identities cannot collide and link to their own pages', () => {
  const { useCart, cartProductPath, cartCanCheckout } = store()
  useCart.getState().add(piece)
  useCart.getState().add({ ...piece, kind: 'crystal', purchasable: false })
  const lines = useCart.getState().lines
  assert.equal(lines.length, 2)
  assert.equal(cartProductPath(lines[0]), '/products/nameplate')
  assert.equal(cartProductPath(lines[1]), '/crystal/nameplate')
  assert.equal(cartCanCheckout(lines), false)
})

test('distinct engraved names and plain pieces remain separate cart lines', () => {
  const { useCart, cartSubtotal } = store()
  useCart.getState().add(piece)
  useCart.getState().add({ ...piece, personalization: engraving })
  useCart.getState().add({ ...piece, personalization: { ...engraving, line1: 'Mona' } })
  const lines = useCart.getState().lines
  assert.equal(lines.length, 3)
  assert.equal(new Set(lines.map((line) => line.key)).size, 3)
  assert.equal(cartSubtotal(lines), 5400)
})

test('matching engraving merges quantities and persists its full details', () => {
  const { useCart, saved } = store()
  useCart.getState().add({ ...piece, personalization: engraving }, 2)
  useCart.getState().add({ ...piece, personalization: { ...engraving } }, 1)
  const lines = useCart.getState().lines
  assert.equal(lines.length, 1)
  assert.equal(lines[0].qty, 3)
  assert.deepEqual(JSON.parse(saved.get('kent-cart')).state.lines[0].personalization, engraving)
  useCart.getState().remove(lines[0].key)
  assert.equal(useCart.getState().lines.length, 0)
})

test('buy now replaces an existing quantity and price with the current selection', () => {
  const { useCart, saved } = store()
  useCart.getState().add(piece, 1)
  useCart.getState().openDrawer()
  useCart.getState().buyNow({ ...piece, unitPrice: 1900 }, 3)
  const state = useCart.getState()
  assert.equal(state.lines.length, 1)
  assert.equal(state.lines[0].qty, 3)
  assert.equal(state.lines[0].unitPrice, 1900)
  assert.equal(state.drawerOpen, false)
  assert.equal(state.notice, null)
  assert.equal(JSON.parse(saved.get('kent-cart')).state.lines[0].qty, 3)
  state.buyNow(piece, 2)
  assert.equal(useCart.getState().lines[0].qty, 2)
})

test('buy now preserves other finishes and engraved pieces and clamps quantity', () => {
  const { useCart, MAX_QTY } = store()
  const engraved = { ...piece, personalization: engraving }
  const otherFinish = { ...piece, finish: { slug: 'black', name: 'Black', hex: '#000000' } }
  useCart.getState().add(engraved, 2)
  useCart.getState().add(otherFinish, 4)
  useCart.getState().buyNow(piece, MAX_QTY + 1)
  const lines = useCart.getState().lines
  assert.equal(lines.length, 3)
  assert.equal(lines[0].qty, 2)
  assert.equal(lines[1].qty, 4)
  assert.equal(lines[2].qty, MAX_QTY)
  useCart.getState().buyNow(piece, 0)
  assert.equal(useCart.getState().lines[2].qty, 1)
})
