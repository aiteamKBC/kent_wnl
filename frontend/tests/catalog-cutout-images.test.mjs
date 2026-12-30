import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'

function load(file) {
  const context = { exports: {}, URL, Set, require: name => {
    if (name.startsWith('../assets/')) {
      assert.ok(existsSync(new URL(`../src/lib/${name}`, import.meta.url)), name)
      return { __esModule: true, default: name }
    }
    return load(name.replace('./', ''))
  } }
  runInNewContext(ts.transpileModule(readFileSync(new URL(`../src/lib/${file}.ts`, import.meta.url), 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS },
  }).outputText, context)
  return context.exports
}
const manifest = load('catalogCutoutManifest')
const images = load('catalogCutoutImages')

test('every audited catalogue photo resolves identically from original and all rendition URLs', () => {
  assert.equal(Object.keys(manifest.catalogCutouts).length, 540)
  for (const [key, asset] of Object.entries(manifest.catalogCutouts)) {
    assert.equal(images.catalogCutoutImage(`https://cdn.test/products/reference-20261227/${key}.jpg?version=1`), asset)
    for (const size of ['thumb', 'card', 'large', 'zoom']) {
      assert.equal(images.catalogCutoutImage(`/renditions/products/reference-20261227/${key}/${size}.webp`), asset)
    }
  }
})

test('unreviewed uploads and unrelated scenes cannot inherit another product photograph', () => {
  for (const source of [undefined, '/products/new/photo.jpg', '/images/scene.webp', '/products/reference-20261227/00000000000000000000000000000000.jpg']) {
    assert.equal(images.catalogCutoutImage(source), undefined)
  }
})

test('engraving uses separate original-proportion canvases for all 19 reviewed surfaces', () => {
  assert.equal(Object.keys(manifest.catalogCanvases).length, 19)
  for (const [key, canvas] of Object.entries(manifest.catalogCanvases)) {
    const original = `/products/reference-20261227/${key}.jpg`
    assert.equal(images.catalogCanvasImage(original), canvas)
    assert.notEqual(canvas, images.catalogCutoutImage(original))
    assert.equal(images.isDimensionPhoto(original), manifest.dimensionPhotos.has(key))
  }
  assert.equal(manifest.dimensionPhotos.size, 236)
})
