import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const code = ts.transpileModule(
  readFileSync(new URL('../src/lib/studioImages.ts', import.meta.url), 'utf8'),
  {
    compilerOptions: { module: ts.ModuleKind.CommonJS },
  },
).outputText
const context = {
  exports: {},
  URL,
  require: (name) => ({ __esModule: true, default: `/assets/${name.split('/').at(-1)}` }),
}
runInNewContext(code, context)
const { studioImageUrl, studioImage } = context.exports
const manifest = JSON.parse(
  readFileSync(new URL('../src/assets/product-cutouts/manifest.json', import.meta.url), 'utf8'),
)

test('every reviewed source and its renditions select the same lossless cutout', () => {
  for (const row of manifest) {
    assert.equal(
      studioImageUrl(`https://cdn.test/media/public/${row.key}.png?version=1`),
      `/assets/${row.asset}`,
    )
    if (row.key.startsWith('products/')) {
      assert.equal(
        studioImageUrl(`https://cdn.test/storage/kent-public/renditions/${row.key}/card.webp`),
        `/assets/${row.asset}`,
      )
    }
  }
})

test('unreviewed uploads, unrelated assets and missing images are unchanged', () => {
  for (const src of [
    undefined,
    '',
    '/images/logo.png',
    '/media/public/products/trust-set/new-upload.png',
    'https://cdn.test/crystal/covers/new-cover.jpg',
  ]) {
    assert.equal(studioImageUrl(src), src)
  }
  assert.equal(studioImage(null), null)
})

test('presentation copy clears opaque srcsets without mutating metadata or API objects', () => {
  const original = '/media/public/products/trust-set/reviewed-460852.png'
  const payload = {
    src: original,
    original,
    alt: 'Trust',
    srcset: 'opaque.webp 800w',
    renditions: { card: '/media/public/renditions/products/trust-set/reviewed-460852/card.webp' },
  }
  const before = JSON.stringify(payload)
  const result = studioImage(payload)
  assert.notEqual(result, payload)
  assert.equal(JSON.stringify(payload), before)
  assert.equal(result.original, original)
  assert.equal(result.alt, 'Trust')
  assert.equal(result.srcset, '')
  assert.equal(result.renditions.card, '/assets/trust-set-studio-v1.webp')
  const unknown = { ...payload, src: '/new.png', renditions: {} }
  assert.equal(studioImage(unknown), unknown)
})
