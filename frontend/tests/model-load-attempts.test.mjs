import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const source = ts.transpileModule(
  readFileSync(new URL('../src/lib/modelLoadAttempts.ts', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS } },
).outputText

function load() {
  const context = { exports: {} }
  runInNewContext(source, context)
  return context.exports
}

test('failed model retries get a fresh loader key without changing the download URL', () => {
  const { modelSourceForAttempt, recordModelLoadFailure } = load()
  for (const url of [
    'https://cdn.test/set.glb',
    'https://cdn.test/set.glb?token=example#preview',
  ]) {
    assert.equal(modelSourceForAttempt(url), url)
    recordModelLoadFailure(url)
    const first = modelSourceForAttempt(url)
    assert.notEqual(first, url)
    recordModelLoadFailure(url)
    const second = modelSourceForAttempt(url)
    assert.notEqual(second, first)
    for (const retry of [first, second]) {
      const request = new URL(retry)
      const original = new URL(url)
      request.hash = original.hash = ''
      assert.equal(request.href, original.href)
    }
  }
})

test('successful models retain caching and a new document resets failed attempts', () => {
  const memory = load()
  memory.recordModelLoadFailure('/broken.glb')
  assert.equal(memory.modelSourceForAttempt('/working.glb'), '/working.glb')
  assert.equal(load().modelSourceForAttempt('/broken.glb'), '/broken.glb')
})
