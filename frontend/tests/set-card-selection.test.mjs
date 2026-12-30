import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const source = ts.transpileModule(readFileSync(new URL('../src/lib/useSetCardSelection.ts', import.meta.url), 'utf8'), {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
}).outputText

function setup() {
  const black = { slug: 'black', default_finish: 'onyx', finishes: [{ slug: 'onyx' }], image: { src: 'black.png' } }
  const green = { slug: 'green', default_finish: 'forest', finishes: [{ slug: 'forest' }], image: { src: 'green.png' } }
  const colors = [black, green].map(p => ({ slug: p.slug, finish: p.finishes[0] }))
  let state = null, detail
  const mocks = {
    react: { useState: () => [state, value => { state = value }] },
    './queries': { useProduct: () => ({ data: detail }) },
    './setColors': { useAllSets: () => ({ data: { results: [black, green] } }), setColors: () => colors },
    './shop': { setImage: p => p.image },
  }
  const ctx = { exports: {}, require: id => mocks[id] }
  runInNewContext(source, ctx)
  return { black, green, colors, render: (p = black) => ctx.exports.useSetCardSelection(p), detail: d => { detail = d } }
}

test('swatches change the real card image and details destination without navigation', () => {
  const app = setup()
  app.render().select(app.colors[1])
  const card = app.render()
  assert.equal(card.source.src, 'green.png')
  assert.equal(card.to, '/products/green?finish=forest')
  assert.equal(card.selected(app.colors[1]), true)
  assert.equal(card.colors, app.colors)
})

test('late responses cannot replace the last selected colour or another card owner', () => {
  const app = setup()
  app.render().select(app.colors[1])
  app.render().select(app.colors[0])
  app.detail({ ...app.green, images_by_finish: { forest: [{ src: 'late-green.png' }] } })
  assert.equal(app.render().source.src, 'black.png')
  assert.equal(app.render(app.green).source.src, 'green.png')
})

test('a finish-specific image is used when the selected product detail arrives', () => {
  const app = setup()
  app.render().select({ slug: 'black', finish: { slug: 'silver' } })
  app.detail({ ...app.black, images_by_finish: { silver: [{ src: 'silver.png' }] } })
  assert.equal(app.render().source.src, 'silver.png')
  assert.equal(app.render().to, '/products/black?finish=silver')
})
