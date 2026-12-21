import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

function compile(path) {
  return ts.transpileModule(readFileSync(new URL(path, import.meta.url), 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX },
  }).outputText
}

const memorySource = compile('../src/lib/homeVideoPlayback.ts')
const heroSource = compile('../src/components/home/HeroSlides.tsx')
const homeSource = compile('../src/pages/KentHomePage.tsx')

function visit() {
  const memory = { exports: {} }
  runInNewContext(memorySource, memory)
  return memory.exports
}

function mount(source, playback, exportName, props = {}) {
  const state = []
  let cursor = 0
  const jsx = (type, props) => ({ type, props })
  const mocks = {
    react: {
      useState(initial) {
        const index = cursor++
        if (!(index in state)) state[index] = typeof initial === 'function' ? initial() : initial
        return [
          state[index],
          (value) => {
            state[index] = typeof value === 'function' ? value(state[index]) : value
          },
        ]
      },
      useRef: (value) => ({ current: value }),
      useEffect() {},
      useCallback: (callback) => callback,
      useId: () => 'test-id',
    },
    'react/jsx-runtime': { jsx, jsxs: jsx },
    'react-router-dom': {
      useLocation: () => ({ hash: '' }),
      useNavigate: () => () => {},
      Link: 'Link',
    },
    '@/lib/homeVideoPlayback': playback,
    '@/lib/useLang': { useLang: () => 'ar', lp: (lang, path = '') => `/${lang}${path}` },
    '@/lib/homeContent': {
      useHomeContent: () => ({ block: () => undefined, text: (_, text) => text }),
    },
    '@/lib/queries': {
      useProduct: () => ({}),
      useProducts: () => ({}),
      useProductTypes: () => ({}),
      useSettings: () => ({}),
    },
    '@/lib/crystal': { useCrystalProducts: () => ({ data: [] }) },
    '@/stores/assistant': { useAssistant: () => () => {} },
    '@/lib/assets': { assetUrl: (path) => path },
    '@/lib/studioImages': { studioImageUrl: (path) => path },
    '@/lib/categoryImageUrl': { categoryImageUrl: (path) => path },
    '@/lib/productPresentation': { stageAttributes: () => ({}) },
  }
  const context = {
    exports: {},
    require: (name) => mocks[name] ?? new Proxy({}, { get: (_, key) => key }),
    window: { matchMedia: () => ({ matches: false }) },
  }
  runInNewContext(source, context)
  return () => {
    cursor = 0
    const root = context.exports[exportName](props)
    const nodes = []
    function walk(node) {
      if (Array.isArray(node)) return node.forEach(walk)
      if (!node || typeof node !== 'object') return
      nodes.push(node)
      walk(node.props?.children)
    }
    walk(root)
    return nodes
  }
}

const heroProps = { items: [], fallback: '/poster.jpg', video: '/hero.webm' }

test('hero plays without looping, then shows a still image across home remounts', () => {
  const memory = visit()
  const render = mount(heroSource, memory, 'HeroSlides', heroProps)
  const video = render().find((node) => node.type === 'video')
  assert.ok(video)
  assert.ok(!video.props.loop)
  video.props.onEnded()
  assert.ok(!render().some((node) => node.type === 'video'))
  assert.ok(render().some((node) => node.type === 'img' && node.props.src === '/poster.jpg'))
  assert.ok(
    !mount(heroSource, memory, 'HeroSlides', heroProps)().some((node) => node.type === 'video'),
  )
  assert.ok(
    mount(heroSource, visit(), 'HeroSlides', heroProps)().some((node) => node.type === 'video'),
  )
})

for (const action of ['skip', 'error']) {
  test(`hero ${action} does not restart the video on a later home visit`, () => {
    const memory = visit()
    const render = mount(heroSource, memory, 'HeroSlides', heroProps)
    const nodes = render()
    if (action === 'skip')
      nodes.find((node) => node.props?.className === 'kh-hero-skip').props.onClick()
    else nodes.find((node) => node.type === 'video').props.onError()
    assert.ok(
      !mount(heroSource, memory, 'HeroSlides', heroProps)().some((node) => node.type === 'video'),
    )
  })
}

test('cycling hero slides cannot replay completed videos', () => {
  const render = mount(heroSource, visit(), 'HeroSlides', {
    ...heroProps,
    items: [
      { id: 1, visible: true, video: '/first.mp4', image: '/first.jpg' },
      { id: 2, visible: true, video: '/second.mp4', image: '/second.jpg' },
    ],
  })
  render()
    .find((node) => node.type === 'video' && node.props.src === '/first.mp4')
    .props.onEnded()
  render()
    .find((node) => node.type === 'video' && node.props.src === '/second.mp4')
    .props.onEnded()
  assert.ok(!render().some((node) => node.type === 'video'))
  render()
    .find((node) => node.props?.className?.includes('kh-hero-dot'))
    .props.onClick()
  assert.ok(!render().some((node) => node.type === 'video'))
})

for (const action of ['ended', 'skip', 'error']) {
  test(`promo ${action} survives navigation, while a new document plays again`, () => {
    const memory = visit()
    const render = mount(homeSource, memory, 'default')
    const nodes = render()
    const video = nodes.find((node) => node.props?.className === 'kh-promo-video')
    assert.ok(video)
    assert.ok(!video.props.loop)
    if (action === 'skip')
      nodes.find((node) => node.props?.className === 'kh-promo-vbtn kh-promo-skip').props.onClick()
    else if (action === 'error') video.props.onError()
    else video.props.onEnded()
    assert.ok(!render().some((node) => node.type === 'video'))
    assert.ok(!mount(homeSource, memory, 'default')().some((node) => node.type === 'video'))
    assert.ok(mount(homeSource, visit(), 'default')().some((node) => node.type === 'video'))
    // Replaying is still available when explicitly requested with the existing button.
    render()
      .find((node) => node.type === 'HomePromoCard')
      .props.onReplay()
    assert.ok(render().some((node) => node.type === 'video'))
    assert.equal(memory.hasFinishedHomeVideo('hero:/hero.webm'), false)
  })
}
