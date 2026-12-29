import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const faces = JSON.parse(readFileSync(new URL('../src/lib/referenceNameplateFaces.json', import.meta.url), 'utf8'))
const context = { exports: {}, require: () => ({ __esModule: true, default: faces }) }
runInNewContext(ts.transpileModule(readFileSync(new URL('../src/lib/nameplateFaces.ts', import.meta.url), 'utf8'), {
  compilerOptions: { module: ts.ModuleKind.CommonJS },
}).outputText, context)

test('updated walnut photo resolves its own engraving coordinates for original and renditions', () => {
  for (const url of [
    '/products/clean-20261229/walnut-nameplate-4f0c2c15aeb7.webp',
    '/renditions/products/clean-20261229/walnut-nameplate-4f0c2c15aeb7/large.webp?v=2',
  ]) {
    const face = context.exports.nameplateFace(url)
    assert.equal(face.reference, true)
    assert.equal(face.tone, 'gold')
    assert.deepEqual(Array.from(face.panel), [21, 25, 79, 60])
    assert.ok(face.path)
  }
  assert.equal(context.exports.nameplateFace('/products/clean-20261229/another-photo.webp'), undefined)
})

test('each current reference nameplate resolves on original and responsive image URLs', () => {
  assert.equal(Object.keys(faces).length, 19)
  for (const [hash, face] of Object.entries(faces)) {
    for (const url of [`https://cdn.example/products/reference-20261227/${hash}.jpg`,
      `https://cdn.example/renditions/products/reference-20261227/${hash}/large.webp?version=1`]) {
      const actual = context.exports.nameplateFace(url)
      assert.equal(actual.slug, face.slug)
      assert.equal(actual.reference, true)
      const [left, top, right, bottom] = actual.panel
      assert.ok(left >= 0 && top >= 0 && right <= 100 && bottom <= 100 && left < right && top < bottom)
    }
  }
  assert.equal(context.exports.nameplateFace('https://cdn.example/new-nameplate.jpg'), undefined)
})
