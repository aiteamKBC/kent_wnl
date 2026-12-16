import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

function load(file, dependencies = {}) {
  const context = {
    exports: {},
    URL,
    Set,
    require: (name) =>
      dependencies[name] ?? {
        __esModule: true,
        default: `/assets/${name.split('/').slice(-2).join('/')}`,
      },
  }
  runInNewContext(
    ts.transpileModule(readFileSync(new URL(`../src/lib/${file}.ts`, import.meta.url), 'utf8'), {
      compilerOptions: { module: ts.ModuleKind.CommonJS },
    }).outputText,
    context,
  )
  return context.exports
}
const derived = load('accessoryStudioImages')
const keys = load('accessoryImageKeys')
const images = load('studioImages', {
  './accessoryStudioImages': derived,
  './accessoryImageKeys': keys,
})

test('every additional reviewed accessory source and rendition resolves to its own cutout', () => {
  assert.ok(Object.keys(derived.accessoryCutouts).length > 100)
  for (const [key, value] of Object.entries(derived.accessoryCutouts)) {
    assert.equal(images.studioImageUrl(`https://cdn.test/${key}.png`), value)
    assert.equal(images.studioImageUrl(`https://cdn.test/renditions/${key}/card.webp`), value)
    assert.equal(images.isAccessoryStudioImage(`https://cdn.test/${key}.png`), true)
  }
})

test('all four previously missing Leyenda cards are supported; new uploads stay untouched', () => {
  for (const [slug, file] of [
    ['pen-holder', '05-pen-holder'],
    ['memo-holder', '07-memo-holder'],
    ['note-holder', '08-note-holder'],
    ['letter-holder', '09-letter-holder'],
  ]) {
    const src = `/products/leyenda-${slug}/Kent-Leyenda-${file}.png`
    assert.notEqual(images.studioImageUrl(src), src)
  }
  const unknown = '/products/leyenda-pen-holder/new-upload.png'
  assert.equal(images.studioImageUrl(unknown), unknown)
  assert.equal(images.isAccessoryStudioImage(unknown), false)
})
