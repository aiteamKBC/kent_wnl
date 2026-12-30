import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'

const context = { exports: {} }
runInNewContext(ts.transpileModule(readFileSync(new URL('../src/lib/purchaseRequest.ts', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText, context)
const { purchaseRequestFor } = context.exports

test('unpriced cart keeps each finish, quantity and personalization without sending a price', () => {
  const result = purchaseRequestFor([
    { slug: 'velora-set', name: 'Velora', qty: 2, finish: { slug: 'brown' }, unitPrice: null,
      personalization: { line1: 'Test', line2: 'Director', style: 'classic', engraving: 'gold' } },
    { slug: 'crystal-gold', name: 'Crystal', qty: 1, kind: 'crystal', unitPrice: null },
  ])
  assert.equal(result.purchaseIntent, true)
  assert.equal(result.purchaseItems.length, 2)
  assert.equal(result.purchaseItems[0].personalization.line1, 'Test')
  assert.equal(result.purchaseItems[0].quantity, 2)
  assert.equal(result.purchaseItems[0].finish, 'brown')
  assert.equal(result.purchaseItems[1].crystal, 'crystal-gold')
  assert.equal(result.purchaseItems[1].product, undefined)
  assert.equal('unitPrice' in result.purchaseItems[0], false)
})
