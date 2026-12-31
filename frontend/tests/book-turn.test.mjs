import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'

const exports = {}
runInNewContext(ts.transpileModule(readFileSync(new URL('../src/lib/bookTurn.ts', import.meta.url), 'utf8'), {
  compilerOptions: { module: ts.ModuleKind.CommonJS },
}).outputText, { exports })
const faces = (...args) => JSON.parse(JSON.stringify(exports.bookTurnFaces(...args)))

test('Arabic forward turn exposes page four under page two, with page three on its reverse', () => {
  assert.deepEqual(faces(0, 2, 42, true), { left: 3, right: 0, front: 1, back: 2 })
})
test('Arabic backward turn restores the exact preceding spread without swapping the reverse face', () => {
  assert.deepEqual(faces(2, 0, 42, true), { left: 3, right: 0, front: 2, back: 1 })
})
test('every interior spread lands with its real right and left page, including an odd final page', () => {
  for (const total of [2, 3, 7, 42]) {
    for (let from = 0; from + 2 < total; from += 2) {
      const next = faces(from, from + 2, total, true)
      assert.equal(next.front, from + 1)
      assert.equal(next.back, from + 2)
      assert.equal(next.left, from + 3 < total ? from + 3 : -1)
      const previous = faces(from + 2, from, total, true)
      assert.equal(previous.right, from)
      assert.equal(previous.back, from + 1)
    }
  }
})
test('single-page return lands the incoming front over the current page instead of flipping it away', () => {
  assert.deepEqual(faces(4, 3, 7, false), { left: -1, right: 4, front: 3, back: -1 })
  assert.deepEqual(faces(3, 4, 7, false), { left: -1, right: 4, front: 3, back: -1 })
})
test('vertical scrolling, diagonal scrolling, taps and slow drags never become page turns', () => {
  for (const [x, y, ms] of [[4, 5, 100], [80, 180, 200], [60, 60, 250], [80, 0, 900]]) {
    assert.equal(exports.bookSwipeDirection(x, y, ms), null)
  }
  assert.equal(exports.bookSwipeDirection(-100, 10, 250), 1)
  assert.equal(exports.bookSwipeDirection(100, 10, 250), -1)
})
