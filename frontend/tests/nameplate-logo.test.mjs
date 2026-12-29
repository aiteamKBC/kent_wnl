import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'

const source = ts.transpileModule(
  readFileSync(new URL('../src/lib/nameplate.ts', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } },
).outputText

function renderer() {
  const decoration = { exports: {}, require: () => JSON.parse(readFileSync(new URL('../src/lib/nameplateOrnaments.json', import.meta.url), 'utf8')) }
  runInNewContext(ts.transpileModule(readFileSync(new URL('../src/lib/nameplateDecoration.ts', import.meta.url), 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, esModuleInterop: true },
  }).outputText, decoration)
  const calls = []
  const urls = new Map()
  const revoked = []
  const ctx = {
    canvas: { width: 1000, height: 500 },
    save() {}, restore() {}, scale() {},
    translate: (...args) => calls.push(['translate', ...args]),
    rotate() {},
    fillRect: (...args) => calls.push(['surface', ...args]),
    beginPath() {}, moveTo() {}, lineTo() {},
    stroke: () => calls.push(['ornament']),
    createLinearGradient: () => ({ addColorStop() {} }),
    measureText: (text) => ({ width: text.length * 20 }),
    fillText: (...args) => calls.push(['text', ...args]),
    drawImage: (image, ...args) => calls.push(['image', image.src, ...args]),
  }
  const canvas = { width: 1000, height: 500, getContext: () => ctx,
    toBlob: (callback) => callback(new Blob([JSON.stringify(calls)], { type: 'image/png' })) }
  const mocks = {
    '@/lib/assets': { assetUrl: (url) => url },
    './nameplateDecoration': decoration.exports,
    '@/lib/studioImages': { studioImageUrl: (url) => url },
    '@/lib/catalogCutoutImages': { catalogCanvasImage: () => undefined },
    '@/lib/nameplateFaces': { nameplateFace: () => ({ panel: [10, 20, 90, 60], blank: true, reference: true, tilt: 0 }) },
  }
  const context = {
    exports: {}, File, Blob,
    require: (id) => mocks[id] ?? {},
    URL: { createObjectURL: (file) => { const url = `blob:${file.name}`; urls.set(url, file); return url },
      revokeObjectURL: (url) => revoked.push(url) },
    Image: class {
      naturalWidth = 1000
      naturalHeight = 500
      async decode() {
        if (urls.get(this.src)?.name === 'broken.png') throw new Error('invalid logo')
      }
    },
    document: { createElement: () => canvas, fonts: { check: () => true } },
  }
  runInNewContext(source, context)
  return { ...context.exports, calls, ctx, revoked }
}

test('full snapshot draws the selected nameplate, logo, name and title together', async () => {
  const r = renderer()
  const logo = new File(['logo'], 'logo.png', { type: 'image/png' })
  const snapshot = await r.nameplateSnapshot('Ahmed', 'Director', 'classic', '/selected-set-plate.png', undefined, 'black', [logo])
  assert.equal(snapshot.type, 'image/png')
  const calls = JSON.parse(await snapshot.text())
  assert.equal(calls[0][1], '/selected-set-plate.png')
  assert.ok(calls.some((call) => call[0] === 'image' && call[1] === 'blob:logo.png'))
  assert.ok(calls.some((call) => call[0] === 'text' && call[1] === 'Ahmed'))
  assert.ok(calls.some((call) => call[0] === 'text' && call[1] === 'Director'))
  assert.deepEqual(r.revoked, ['blob:logo.png'])
})

test('selected plate metal and CAD ornament appear in the saved proof; original defaults stay untouched', async () => {
  const original = renderer()
  await original.nameplateSnapshot('Ahmed', 'Director', 'classic', '/plate.png')
  assert.ok(!original.calls.some(c => c[0] === 'surface' || c[0] === 'ornament'))
  const selected = renderer()
  const file = await selected.nameplateSnapshot('Ahmed', 'Director', 'classic', '/plate.png', undefined, 'black', [], {
    plate_color: 'silver', ornament: 'cad-55', font_scale: 1.15,
  })
  assert.ok(file)
  assert.ok(selected.calls.some(c => c[0] === 'surface'))
  assert.ok(selected.calls.some(c => c[0] === 'ornament'))
  assert.ok(selected.calls.some(c => c[0] === 'text' && c[1] === 'Ahmed'))
})

test('invalid logo blocks full export instead of returning a silently incomplete plate', async () => {
  const r = renderer()
  for (const name of ['broken.png', 'logo.pdf']) {
    const snapshot = await r.nameplateSnapshot('Ahmed', 'Director', 'classic', '/selected-set-plate.png', undefined, 'black', [new File(['bad'], name)])
    assert.equal(snapshot, null)
  }
})

test('logos fit their reserved column without distortion or overlapping the lettering area', () => {
  const r = renderer()
  r.paintNameplateText(r.ctx, 'Ahmed', 'Director', 'classic', '/plate.png', 'gold', [
    { src: 'wide', naturalWidth: 400, naturalHeight: 100 },
    { src: 'tall', naturalWidth: 50, naturalHeight: 300 },
  ])
  const logos = r.calls.filter((call) => call[0] === 'image')
  for (const [index, [, , x, y, width, height]] of logos.entries()) {
    assert.ok(x >= -400 && x + width < -160)
    assert.ok(y >= -100 && y + height <= 100)
    assert.ok(Math.abs(width / height - (index === 0 ? 4 : 1 / 6)) < 0.0001)
  }
})
