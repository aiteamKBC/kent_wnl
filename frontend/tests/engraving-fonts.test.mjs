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

test('visible fonts are distinct and offer Arabic and English choices', () => {
  const offered = ENGRAVING_FONTS.filter((font) => !font.hidden)
  assert.ok(offered.some((font) => font.group === 'ar'))
  assert.ok(offered.some((font) => font.group === 'en'))
  assert.equal(new Set(ENGRAVING_FONTS.map((font) => font.id)).size, ENGRAVING_FONTS.length)
  assert.equal(new Set(offered.map((font) => font.font)).size, offered.length)
  for (const font of offered) assert.ok(!font.ar.includes('?'))
})

test('each font uses installed CSS for name and title weights; previews use the selected family', () => {
  const imports = [...raw.matchAll(/import '(@fontsource\/[^']+\.css)'/g)].map((match) => match[1])
  const globalCss = readFileSync(new URL('../src/styles/index.css', import.meta.url), 'utf8')
  imports.push(
    ...[...globalCss.matchAll(/@import '(@fontsource\/[^']+\.css)'/g)].map((match) => match[1]),
  )
  const variableCss = readFileSync(new URL('../src/styles/site-variable-fonts.css', import.meta.url), 'utf8')
  function variableFont(family, weight) {
    if (!globalCss.includes("@import './site-variable-fonts.css'")) return false
    return variableCss.split('@font-face').some((face) => {
      const range = face.match(/font-weight: (\d+) (\d+);/)
      const file = face.match(/url\((@fontsource-variable\/[^)]+)\)/)
      return face.includes("font-family: '" + family + "';") && range && file &&
        Number(range[1]) <= weight && weight <= Number(range[2]) && existsSync(require.resolve(file[1]))
    })
  }
  const localCss = readFileSync(new URL('../src/styles/engraving-fonts.css', import.meta.url), 'utf8')
  const localFonts = new Map(
    [...localCss.matchAll(/font-family: '([^']+)'; src: url\('([^']+)'\)/g)].map((m) => [m[1], m[2]]),
  )
  for (const path of localFonts.values())
    assert.ok(existsSync(new URL(`../public${path}`, import.meta.url)), path)
  for (const path of imports) assert.ok(existsSync(require.resolve(path)), path)
  for (const font of ENGRAVING_FONTS) {
    const text = font.group === 'ar' ? '\u0623\u062d\u0645\u062f' : 'Ahmed'
    for (const weight of [undefined, 400]) {
      const selected = fontFor(font.id, text, weight)
      const family = font.group === 'ar' ? font.family : font.latin
      assert.equal(selected.family, family)
      const packageName = font.font.toLowerCase().replaceAll(' ', '-')
      assert.ok(
        variableFont(font.font, selected.weight) ||
        localFonts.has(family.split(',')[0].replaceAll("'", '').trim()) ||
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
