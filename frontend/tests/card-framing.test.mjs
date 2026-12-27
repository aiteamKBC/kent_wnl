import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const bounds = JSON.parse(readFileSync(new URL('../src/lib/cardSubjectBounds.json', import.meta.url), 'utf8'))
const context = { exports: {}, URL, require: () => bounds }
runInNewContext(ts.transpileModule(
  readFileSync(new URL('../src/lib/cardFraming.ts', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS } },
).outputText, context)
const { cardFraming } = context.exports

test('original and responsive URLs keep the same framing across hosts and query strings', () => {
  const key = Object.keys(bounds)[0]
  const original = cardFraming(`https://cdn.example/products/reference-20261227/${key}.jpg`)
  const rendition = cardFraming(`https://other.example/renditions/products/reference-20261227/${key}/card.webp?v=2`)
  assert.ok(original)
  assert.deepEqual(original, rendition)
  assert.equal(cardFraming('/products/new-upload.jpg'), undefined)
  assert.equal(cardFraming(`/crystal/covers/${key}.jpg`), undefined)
  assert.equal(cardFraming(undefined), undefined)
})

test('every measured subject stays centered inside the safe frame at mobile and desktop sizes', () => {
  for (const [key, [left, top, right, bottom]] of Object.entries(bounds)) {
    const style = cardFraming(`/products/reference-20261227/${key}.jpg`)
    const scale = style['--card-scale']
    const x = parseFloat(style['--card-x']) / 100
    const y = parseFloat(style['--card-y']) / 100
    for (const width of [110, 320, 480]) {
      const edges = [(.5+(left-.5)*scale+x)*width, (.5+(top-.5)*scale+y)*width,
        (.5+(right-.5)*scale+x)*width, (.5+(bottom-.5)*scale+y)*width]
      assert.ok(edges[0] >= .0599*width && edges[1] >= .0599*width, key)
      assert.ok(edges[2] <= .9401*width && edges[3] <= .9401*width, key)
      assert.ok(Math.abs((edges[0]+edges[2])/2-width/2) < .001, key)
      assert.ok(Math.abs((edges[1]+edges[3])/2-width/2) < .001, key)
    }
  }
})
