import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'

test('catalog filters retain same-language results but language switching clears old-language placeholders', () => {
  for (const lang of ['ar', 'en']) {
    let options
    const mocks = {
      '@tanstack/react-query': { useQuery: value => { options = value; return {} } },
      './useLang': { useLang: () => lang },
      './api': {},
    }
    const ctx = { exports: {}, require: name => mocks[name] }
    runInNewContext(ts.transpileModule(readFileSync(new URL('../src/lib/queries.ts', import.meta.url), 'utf8'), {
      compilerOptions: { module: ts.ModuleKind.CommonJS },
    }).outputText, ctx)
    ctx.exports.useProducts({ q: 'desk' })
    const previous = { results: [{ name: lang === 'ar' ? 'مكتب' : 'Desk' }] }
    assert.equal(options.placeholderData(previous, { queryKey: ['products', {}, lang] }), previous)
    assert.equal(options.placeholderData(previous, { queryKey: ['products', {}, lang === 'ar' ? 'en' : 'ar'] }), undefined)
    assert.equal(options.placeholderData(undefined, undefined), undefined)
  }
})
