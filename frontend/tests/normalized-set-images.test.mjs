import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const root = new URL('../../', import.meta.url)
const manifest = JSON.parse(readFileSync(new URL('frontend/src/assets/set-frames/manifest.json', root)))
const hash = (bytes) => createHash('sha256').update(bytes).digest('hex')

function load(file) {
  if (file.endsWith('.json')) return { __esModule: true, default: JSON.parse(readFileSync(new URL(`frontend/src/lib/${file}`, root), 'utf8')) }
  const url = new URL(`frontend/src/lib/${file}.ts`, root)
  const context = {
    exports: {}, URL, Set, Map,
    require: (name) => name.startsWith('../assets/')
      ? { __esModule: true, default: name }
      : load(name.replace('./', '')),
  }
  runInNewContext(ts.transpileModule(readFileSync(url, 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS },
  }).outputText, context)
  return context.exports
}

test('all 19 set photos share visible area, horizontal center and ground line without clipping', () => {
  assert.equal(manifest.length, 19)
  for (const frame of manifest) {
    const [left, , right, bottom] = frame.bounds
    assert.ok(Math.abs((left + right) / 2 * frame.scale + frame.x - 500) < 0.001)
    assert.ok(Math.abs(bottom * frame.scale + frame.y - 610) < 0.001)
    assert.ok(Math.abs(frame.area - 340000) < 0.001)
    const [x1, y1, x2, y2] = frame.visible_bounds
    assert.ok(x1 * frame.scale + frame.x >= 0)
    assert.ok(y1 * frame.scale + frame.y >= 0)
    assert.ok(x2 * frame.scale + frame.x <= 1000)
    assert.ok(y2 * frame.scale + frame.y <= 700)
  }
})

test('display frames embed the original product and shadow bytes with one uniform scale', () => {
  for (const frame of manifest) {
    const svg = readFileSync(new URL(`frontend/src/assets/set-frames/${frame.asset}`, root), 'utf8')
    const layers = [...svg.matchAll(/href="data:image\/(?:webp|png);base64,([^"]+)"/g)]
      .map((match) => Buffer.from(match[1], 'base64'))
    const original = readFileSync(new URL(frame.source, root))
    assert.equal(hash(original), frame.source_sha256)
    assert.deepEqual(layers.at(-1), original)
    assert.equal(layers.length, frame.shadow ? 2 : 1)
    if (frame.shadow) assert.deepEqual(layers[0], readFileSync(new URL(frame.shadow, root)))
    assert.match(svg, /viewBox="0 0 1000 700"/)
    assert.match(svg, /scale\([\d.]+\)/)
    assert.doesNotMatch(svg, /<filter|<rect|<clipPath|<mask/)
  }
})

test('shared resolver uses normalized frames for sets only and preserves unknown uploads', () => {
  const images = load('studioImages')
  const sets = load('setStudioImages')
  assert.deepEqual(new Set(manifest.map((frame) => frame.key)), new Set(sets.setImageKeys))
  for (const frame of manifest) {
    for (const source of [`https://cdn.test/${frame.key}.png`, `https://cdn.test/renditions/${frame.key}/card.webp`]) {
      assert.equal(images.studioImageUrl(source), `../assets/set-frames/${frame.asset}`)
    }
  }
  assert.match(images.studioImageUrl('/products/leyenda-pen-holder/Kent-Leyenda-05-pen-holder.png'), /accessory-cutouts/)
  assert.match(images.studioImageUrl('/crystal/covers/gold-crystal-watch-1.png'), /product-cutouts/)
  const unknown = '/products/trust-set/new-upload.png'
  assert.equal(images.studioImageUrl(unknown), unknown)
})
