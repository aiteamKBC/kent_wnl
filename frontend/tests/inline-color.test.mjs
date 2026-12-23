import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'

const source = ts.transpileModule(readFileSync(new URL('../src/lib/useInlineColor.ts', import.meta.url), 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText
function harness() {
  const states = [], refs = [], requests = []
  let cursor = 0, refCursor = 0
  const exports = {}
  const client = {
    getQueryData: () => undefined,
    fetchQuery: ({ queryKey }) => new Promise((resolve, reject) => requests.push({ queryKey, resolve, reject })),
  }
  runInNewContext(source, { exports, require: (name) => ({
    react: {
      useState: (initial) => { const i = cursor++; if (!(i in states)) states[i] = initial; return [states[i], (value) => { states[i] = value }] },
      useRef: (initial) => refs[refCursor++] ?? (refs[refCursor - 1] = { current: initial }),
    },
    '@tanstack/react-query': { useQueryClient: () => client },
    './useLang': { useLang: () => 'ar' },
    './api': {},
  })[name] })
  return { requests, render: (owner = 'piece') => { cursor = 0; refCursor = 0; return exports.useInlineColor(owner) } }
}
test('a late response cannot replace the last chosen color', async () => {
  const h = harness(), hook = h.render()
  const brown = hook.select('brown-piece', 'brown')
  const silver = hook.select('silver-piece', 'silver')
  h.requests[1].resolve({ slug: 'silver-piece' })
  await silver
  h.requests[0].resolve({ slug: 'brown-piece' })
  assert.equal(await brown, undefined)
  assert.equal(h.render().selected.product.slug, 'silver-piece')
})
test('failed color loads preserve the current piece and expose retry state', async () => {
  const h = harness()
  const first = h.render().select('black-piece', 'black')
  h.requests[0].resolve({ slug: 'black-piece' }); await first
  const second = h.render().select('silver-piece', 'silver')
  assert.equal(h.render().selected.product.slug, 'black-piece')
  h.requests[1].reject(new Error('offline')); await second
  assert.equal(h.render().selected.product.slug, 'black-piece')
  assert.equal(h.render().error, true)
  assert.equal(h.render().busy, false)
})
test('switching the owning product cannot show another products selection', async () => {
  const h = harness()
  const first = h.render().select('silver-piece', 'silver')
  h.requests[0].resolve({ slug: 'silver-piece' }); await first
  assert.equal(h.render('different-piece').selected, null)
})

test('leaving a piece discards its preview and cancels its late color response', async () => {
  const h = harness()
  const old = h.render().select('brown-pad', 'brown')
  h.render().reset()
  assert.equal(h.render().selected, null)
  const next = h.render().select('green-holder', 'green')
  h.requests[1].resolve({ slug: 'green-holder' }); await next
  h.requests[0].resolve({ slug: 'brown-pad' })
  assert.equal(await old, undefined)
  assert.equal(h.render().selected.product.slug, 'green-holder')
  h.render().reset()
  assert.equal(h.render().selected, null)
})
