import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'

const context = { exports: {} }
runInNewContext(ts.transpileModule(readFileSync(new URL('../src/lib/cartLabels.ts', import.meta.url), 'utf8'), {
  compilerOptions: { module: ts.ModuleKind.CommonJS },
}).outputText, context)
const { localizeCartLine } = context.exports
const line = { key: 'trust::green', slug: 'trust', name: 'طقم تراست', collection: 'تراست',
  finish: { slug: 'green', name: 'زيتي وأسود', hex: '#345' }, unitPrice: 9000, qty: 2,
  personalization: { line1: 'اسم العميل', line2: 'مدير', style: 'classic' }, image: '/saved.png', purchasable: true }

test('a persisted Arabic cart displays English labels without changing saved purchase data', () => {
  const before = JSON.stringify(line)
  const product = { name: 'Trust desk set', collection: { name: 'Trust' }, finishes: [{ slug: 'green', name: 'Olive and black' }] }
  const displayed = localizeCartLine(line, 'en', product)
  assert.equal(displayed.name, 'Trust desk set')
  assert.equal(displayed.finish.name, 'Olive and black')
  for (const key of ['key', 'slug', 'unitPrice', 'qty', 'image', 'purchasable', 'personalization']) assert.equal(displayed[key], line[key])
  assert.equal(JSON.stringify(line), before)
})

test('switching back to Arabic resolves labels by finish identity, not list order', () => {
  const displayed = localizeCartLine({ ...line, name: 'Trust', finish: { ...line.finish, name: 'Olive' } }, 'ar',
    { name: 'طقم تراست', collection: { name: 'تراست' }, finishes: [{ slug: 'other', name: 'فضي' }, { slug: 'green', name: 'زيتي' }] })
  assert.equal(displayed.name, 'طقم تراست')
  assert.equal(displayed.finish.name, 'زيتي')
})

test('crystal labels use their requested-language field', () => {
  const displayed = localizeCartLine({ ...line, kind: 'crystal', finish: null }, 'en', undefined,
    { name: { ar: 'ساعة كريستال', en: 'Crystal clock' } })
  assert.equal(displayed.name, 'Crystal clock')
  assert.equal(displayed.finish, null)
})

test('loading, missing translations and failures do not expose other-language saved labels', () => {
  const pending = localizeCartLine(line, 'en')
  assert.equal(pending.name, 'Selected product')
  assert.equal(pending.finish.name, 'Selected finish')
  const invalid = localizeCartLine(line, 'en', { name: 'طقم تراست', collection: { name: 'تراست' }, finishes: [] })
  assert.equal(invalid.name, 'Selected product')
  assert.equal(localizeCartLine(line, 'ar').name, line.name)
})
