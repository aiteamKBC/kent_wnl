import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const context = {
  exports: {},
  Set,
  require: (name) =>
    name === './sets'
      ? { SETS_TYPE: 'full-sets' }
      : name === './cardFraming'
        ? { cardFraming: () => undefined }
      : name === './productContactShadows'
        ? { contactShadow: () => undefined }
        : { studioImageUrl: (src) => (src === '/reviewed.png' ? '/reviewed.webp' : src) },
}
runInNewContext(
  ts.transpileModule(
    readFileSync(new URL('../src/lib/productPresentation.ts', import.meta.url), 'utf8'),
    { compilerOptions: { module: ts.ModuleKind.CommonJS } },
  ).outputText,
  context,
)
const { productStage, stageAttributes } = context.exports

test('existing metadata classifies new products without product-name matching', () => {
  assert.equal(productStage({ is_full_set: true, product_type: 'other' }), 'set')
  assert.equal(productStage({ is_full_set: false, product_type: 'full-sets' }), 'set')
  for (const product_type of [
    'desk-pads',
    'nameplates',
    'pen-holders',
    'trays-files',
    'boxes',
    'accessories',
  ]) {
    assert.equal(productStage({ is_full_set: false, product_type }), 'accessory')
  }
  assert.equal(productStage({ is_full_set: false, product_type: 'future-unknown' }), undefined)
})

test('unreviewed photographs and unknown categories never opt into the new environment', () => {
  assert.equal(stageAttributes('crystal', '/new-photo.jpg')['data-stage-ready'], undefined)
  assert.equal(stageAttributes('crystal', null)['data-stage-ready'], undefined)
  assert.equal(
    stageAttributes({ is_full_set: false, product_type: 'unknown' }, '/reviewed.png')[
      'data-stage-ready'
    ],
    undefined,
  )
  assert.equal(stageAttributes('crystal', '/reviewed.png')['data-stage-ready'], 'true')
  const image = { src: '/new-photo.jpg', renditions: { card: '/reviewed.png' } }
  const before = JSON.stringify(image)
  assert.equal(stageAttributes('accessory', image)['data-stage-ready'], 'true')
  assert.equal(JSON.stringify(image), before)
})
