import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const source = ts.transpileModule(
  readFileSync(new URL('../src/lib/useHashScroll.ts', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS } },
).outputText

function navigationHarness() {
  const previous = { current: null }
  const scrolls = []
  let location
  let navigationType
  let effect
  let cleanup
  const context = {
    exports: {},
    require: (name) =>
      name === 'react'
        ? {
            useRef: () => previous,
            useEffect: (callback) => {
              effect = callback
            },
          }
        : { useLocation: () => location, useNavigationType: () => navigationType },
    window: {
      scrollY: 500,
      scrollTo: (options) => scrolls.push(options),
      addEventListener() {},
      removeEventListener() {},
      setTimeout: () => 1,
      clearTimeout() {},
    },
    document: {
      querySelector: () => null,
      getElementById: () => ({ getBoundingClientRect: () => ({ top: 300 }) }),
    },
    ResizeObserver: class {
      observe() {}
      disconnect() {}
    },
  }
  runInNewContext(source, context)
  return (next, type = 'PUSH') => {
    cleanup?.()
    location = { pathname: '/ar', hash: '', search: '', key: 'initial', ...next }
    navigationType = type
    scrolls.length = 0
    context.exports.useHashScroll()
    cleanup = effect()
    return scrolls.map(({ top }) => top)
  }
}

for (const pathname of ['/ar', '/en', '/ar/', '/en/']) {
  test(`fresh ${pathname} load overrides an old restored scroll position`, () => {
    const navigate = navigationHarness()
    assert.deepEqual(navigate({ pathname }, 'POP'), [0])
    // React StrictMode repeats the initial effect.
    assert.deepEqual(navigate({ pathname }, 'POP'), [0])
  })
}

test('homepage links and history return to the hero', () => {
  const navigate = navigationHarness()
  navigate({ pathname: '/ar/products', key: 'product' }, 'POP')
  assert.deepEqual(navigate({ key: 'home' }), [0])
  assert.deepEqual(navigate({ key: 'home-again' }), [0])
  assert.deepEqual(navigate({ key: 'back-home' }, 'POP'), [0])
})

test('in-site section links still scroll to their target', () => {
  const navigate = navigationHarness()
  navigate({}, 'POP')
  assert.deepEqual(navigate({ hash: '#home-catalogue', key: 'section' }), [784])
})

test('other pages retain browser back restoration', () => {
  const navigate = navigationHarness()
  navigate({}, 'POP')
  assert.deepEqual(navigate({ pathname: '/ar/products', key: 'back' }, 'POP'), [])
})

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8')
const boot = html.match(/<script>([\s\S]*?)<\/script>/)[1]
for (const pathname of ['/', '/ar', '/en/']) {
  test(`document boot clears stale section hashes on ${pathname}`, () => {
    const replacements = []
    const scrolls = []
    const state = { key: 'saved-history-entry' }
    const history = {
      state,
      scrollRestoration: 'auto',
      replaceState: (...args) => replacements.push(args),
    }
    runInNewContext(boot, {
      location: { pathname, hash: '#home-catalogue', search: '?campaign=test' },
      history,
      window: { scrollTo: (options) => scrolls.push(options.top) },
      document: { documentElement: { dataset: {} }, querySelector: () => ({ setAttribute() {} }) },
      localStorage: { getItem: () => null },
    })
    assert.equal(history.scrollRestoration, 'manual')
    assert.deepEqual(replacements, [[state, '', `${pathname}?campaign=test`]])
    assert.deepEqual(scrolls, [0])
  })
}
