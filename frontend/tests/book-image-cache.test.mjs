import assert from 'node:assert/strict'
import test from 'node:test'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'
const exports = {}
runInNewContext(ts.transpileModule(readFileSync(new URL('../src/lib/bookImageCache.ts', import.meta.url), 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText, { exports })
test('preloading and turning reuse one decoded image, including reverse navigation', async () => {
  let count = 0
  const cache = exports.createBookImageCache(() => ({ decode: () => { count++; return Promise.resolve() } }))
  const preload = cache.prepare('page-2')
  assert.equal(cache.prepare('page-2'), preload)
  await preload
  await cache.prepare('page-3')
  await cache.prepare('page-2')
  assert.equal(count, 2)
  cache.retain(['page-3'])
  await cache.prepare('page-2')
  assert.equal(count, 3)
})
test('failed decoding can be retried instead of leaving navigation stuck', async () => {
  let count = 0
  const cache = exports.createBookImageCache(() => ({ decode: () => ++count === 1 ? Promise.reject(new Error('offline')) : Promise.resolve() }))
  await assert.rejects(cache.prepare('page-2'), /offline/)
  await cache.prepare('page-2')
  assert.equal(count, 2)
})
