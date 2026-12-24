import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'

const context = { exports: {} }
runInNewContext(ts.transpileModule(
  readFileSync(new URL('../src/lib/shop.ts', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS } },
).outputText, context)
const { cartLineFor, selectionCartLineFor } = context.exports
const item = {
  slug: 'linora-set', name: 'Linora', collection: { name: 'Linora' },
  price: null, is_purchasable: false, in_stock: true,
  default_finish: 'walnut', finishes: [{ slug: 'walnut', name: 'Walnut', swatch_hex: '#654321' }],
  image: { src: '/original.webp', renditions: {} }, card_image: null,
}

test('sets and pieces can be saved without enabling direct purchase or inventing a price', () => {
  for (const slug of ['linora-set', 'linora-desk-pad', 'linora-nameplate']) {
    const product = { ...item, slug }
    const saved = selectionCartLineFor(product)
    assert.equal(saved.slug, slug)
    assert.equal(saved.unitPrice, null)
    assert.equal(saved.purchasable, false)
    assert.equal(saved.finish.slug, 'walnut')
    assert.equal(cartLineFor(product), null)
  }
})

test('a published price alone does not grant checkout; purchasability and stock remain distinct', () => {
  const priced = { ...item, price: 250 }
  assert.equal(selectionCartLineFor(priced).unitPrice, 250)
  assert.equal(selectionCartLineFor(priced).purchasable, false)
  assert.equal(cartLineFor(priced), null)
  const enabled = { ...priced, is_purchasable: true }
  assert.equal(selectionCartLineFor(enabled).purchasable, true)
  assert.equal(cartLineFor(enabled).unitPrice, 250)
  assert.equal(selectionCartLineFor({ ...enabled, in_stock: false }).purchasable, false)
})
