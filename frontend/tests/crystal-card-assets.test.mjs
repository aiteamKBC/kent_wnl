import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const source = ts.transpileModule(
  readFileSync(new URL('../src/lib/crystalCardAssets.ts', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS } },
).outputText
const context = {
  exports: {},
  URL,
  require: (name) => ({ __esModule: true, default: name }),
}
runInNewContext(source, context)
const { crystalCardAsset } = context.exports
const presentationContext = {
  exports: {},
  require: () => ({ crystalCardAsset }),
}
runInNewContext(ts.transpileModule(
  readFileSync(new URL('../src/lib/crystalPresentation.ts', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS } },
).outputText, presentationContext)
const { crystalPresentationImages } = presentationContext.exports

const jsx = (type, props) => ({ type, props })
function component(file, mocks) {
  const ctx = { exports: {}, require: name => mocks[name] ?? { jsx, jsxs: jsx } }
  runInNewContext(ts.transpileModule(readFileSync(new URL(file, import.meta.url), 'utf8'),
    { compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX } }).outputText, ctx)
  return ctx.exports
}
const { CrystalCardMedia } = component('../src/components/product/CrystalCardMedia.tsx', {
  '@/lib/crystalCardAssets': { crystalCardAsset },
})
const { CommerceCrystalMedia } = component('../src/components/product/CommerceCrystalMedia.tsx', {
  './CrystalCardMedia': { CrystalCardMedia },
})

test('reviewed products show the same studio photo on details and cards without modifying originals', () => {
  const cover = '/crystal/covers/gold-crystal-watch-1.jpg'
  const originals = ['/crystal/gallery/gold-crystal-watch-2.jpg']
  assert.deepEqual([...crystalPresentationImages(cover, originals)], [cover])
  assert.deepEqual(originals, ['/crystal/gallery/gold-crystal-watch-2.jpg'])
})

test('new products retain their unique original gallery until a studio photo is reviewed', () => {
  assert.deepEqual([...crystalPresentationImages('/new.jpg', ['/new.jpg', '/angle.jpg'])], ['/new.jpg', '/angle.jpg'])
  assert.deepEqual([...crystalPresentationImages('', ['/angle.jpg'])], ['/angle.jpg'])
})

test('CDN cover URLs with query strings resolve to the correct bronze scene', () => {
  const asset = crystalCardAsset(
    'https://cdn.test/storage/v1/object/public/kent-public/crystal/covers/gold-watch-cards-thin-pen-3.jpg?v=2',
  )
  assert.match(asset.src, /crystal-card-scenes\/gold-watch-cards-thin-pen-noir-v1.png$/)
  assert.equal(asset.shadow, undefined)
})

test('approved covers use complete bronze scenes without an extra shadow', () => {
  for (const key of [
    'gold-crystal-watch-1', 'gold-watch-cards-thick-pen-3',
    'gold-watch-black-base-2pens-2', 'silver-watch-black-base-2pens-2',
    'gold-watch-cards-thin-pen-3', 'gold-watch-cards-pen-1',
    'gold-watch-black-pen-2', 'gold-crystal-watch-black-base-pens-1',
    'silver-watch-black-base-2black-pens-3', 'silver-watch-cards-thin-4',
    'silver-watch-cards-thick-pen-2', 'silver-watch-black-pen-card-3',
  ]) {
    const asset = crystalCardAsset(`/media/public/crystal/covers/${key}.jpg`)
    assert.match(asset.src, /crystal-card-scenes\/.*-noir-v1.png$/)
    assert.equal(asset.composite, true)
    assert.equal(asset.shadow, undefined)
    // Resolve the actual components, including the cover URL saved by an older cart.
    const savedSource = `https://cdn.test/storage/v1/object/public/kent-public/crystal/covers/${key}.jpg?v=2`
    const commerce = CommerceCrystalMedia({ source: savedSource })
    const cartImage = commerce.type(commerce.props)
    const detailImage = CrystalCardMedia({ source: savedSource, alt: '', className: 'kc-detail-image' })
    assert.equal(cartImage.props.children.props.src, asset.src)
    assert.equal(cartImage.props.children.props.src, detailImage.props.children.props.src)
    assert.equal(cartImage.props['data-stage-composite'], 'true')
    assert.equal(cartImage.props['data-product-stage'], 'crystal')
  }
})

test('unknown uploads, detail gallery images and other categories are never substituted', () => {
  for (const source of [
    '/crystal/covers/new-product.jpg',
    '/crystal/gallery/gold-watch-cards-thin-pen-3.jpg',
    '/products/gold-watch-cards-thin-pen-3.jpg',
    'https://[invalid',
  ])
    assert.equal(crystalCardAsset(source), undefined)
})
