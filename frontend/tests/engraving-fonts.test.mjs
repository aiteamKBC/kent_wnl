import assert from 'node:assert/strict'
import { readFileSync, existsSync } from 'node:fs'
import { createRequire } from 'node:module'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'

const require = createRequire(import.meta.url)
const raw = readFileSync(new URL('../src/lib/nameplate.ts', import.meta.url), 'utf8')
const source = ts.transpileModule(raw, {
  compilerOptions: { module: ts.ModuleKind.CommonJS },
}).outputText
const context = {
  exports: {},
  require: (name) => (name.endsWith('.css') ? {} : { assetUrl: (path) => path }),
}
runInNewContext(source, context)
const { ENGRAVING_FONTS, fontFor } = context.exports

test('20 distinct visible fonts offer 10 Arabic and 10 English choices', () => {
  const offered = ENGRAVING_FONTS.filter((font) => !font.hidden)
  assert.equal(offered.filter((font) => font.group === 'ar').length, 10)
  assert.equal(offered.filter((font) => font.group === 'en').length, 10)
  assert.equal(new Set(ENGRAVING_FONTS.map((font) => font.id)).size, ENGRAVING_FONTS.length)
  assert.equal(new Set(offered.map((font) => font.font)).size, 20)
  for (const font of offered) assert.ok(!font.ar.includes('?'))
})

test('each font uses installed CSS for name and title weights; previews use the selected family', () => {
  const imports = [...raw.matchAll(/import '(@fontsource\/[^']+\.css)'/g)].map((match) => match[1])
  const globalCss = readFileSync(new URL('../src/styles/index.css', import.meta.url), 'utf8')
  imports.push(
    ...[...globalCss.matchAll(/@import '(@fontsource\/[^']+\.css)'/g)].map((match) => match[1]),
  )
  for (const path of imports) assert.ok(existsSync(require.resolve(path)), path)
  for (const font of ENGRAVING_FONTS) {
    const text = font.group === 'ar' ? '\u0623\u062d\u0645\u062f' : 'Ahmed'
    for (const weight of [undefined, 400]) {
      const selected = fontFor(font.id, text, weight)
      const family = font.group === 'ar' ? font.family : font.latin
      assert.equal(selected.family, family)
      const packageName = font.font.toLowerCase().replaceAll(' ', '-')
      assert.ok(
        imports.includes(`@fontsource/${packageName}/${selected.weight}.css`),
        `${font.id}: ${selected.weight}`,
      )
    }
  }
})

test('server accepts every frontend engraving identifier including older saved choices', () => {
  const backend = readFileSync(
    new URL('../../backend/apps/leads/request_details.py', import.meta.url),
    'utf8',
  )
  const ids = [...backend.match(/ENGRAVING_STYLES = \[([\s\S]*?)\]/)[1].matchAll(/"([^"]+)"/g)].map(
    (match) => match[1],
  )
  assert.deepEqual([...ENGRAVING_FONTS.map((font) => font.id)].sort(), ids.sort())
})
