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
const sets = load('setStudioImages')
const images = load('studioImages', { './setStudioImages': sets })

test('all current set primary images are classified and have a separate presentation asset', () => {
  assert.equal(sets.setImageKeys.size, 19)
  for (const key of sets.setImageKeys) {
    for (const src of [
      `https://cdn.test/${key}.png`,
      `https://cdn.test/renditions/${key}/card.webp`,
    ]) {
      assert.equal(images.isSetStudioImage(src), true)
      assert.notEqual(images.studioImageUrl(src), src)
    }
  }
})

test('set matching does not treat unknown uploads or accessory photos as set photos', () => {
  for (const src of [
    undefined,
    '/products/leyenda-set/new-upload.png',
    '/products/leyenda-pen-holder/Kent-Leyenda-05-pen-holder.png',
  ]) {
    assert.equal(images.isSetStudioImage(src), false)
  }
})
