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

function mount(source, playback, exportName, props = {}, queryMocks = {}) {
  const state = []
  const effects = []
  let cursor = 0
  const jsx = (type, props) => ({ type, props })
  const mocks = {
    react: {
      lazy: () => "LazyPreview",
      Suspense: "Suspense",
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
      useEffect(effect) { effects.push(effect) },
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
      ...queryMocks,
    },
    '@/lib/crystal': { useCrystalProducts: () => ({ data: [] }) },
    '@/lib/setColors': { uniqueSetFamilies: (products) => products, isCrystalPiece: () => false },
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
  const render = () => {
    cursor = 0
    effects.length = 0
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
  render.effects = effects
  return render
}

const heroProps = { items: [], fallback: '/poster.jpg', video: '/hero.webm' }

test('home waits for configuration once and retains content during background refresh', () => {
  let settings = { isPending: true }
  const render = mount(homeSource, visit(), 'default', {}, { useSettings: () => settings })
  const loading = render()
  assert.ok(loading.some((node) => node.props?.role === 'status'))
  assert.ok(!loading.some((node) => node.props?.blockKey === 'hero'))
  settings = { data: { media_slots: {} }, isPending: false }
  const ready = render()
  const blocks = ready.filter((node) => node.props?.blockKey).map((node) => node.props.blockKey)
  assert.ok(blocks.includes('hero') && blocks.includes('sets') && blocks.includes('crystal'))
  settings = { data: { media_slots: {} }, isPending: false, isFetching: true }
  assert.deepEqual(render().filter((node) => node.props?.blockKey).map((node) => node.props.blockKey), blocks)
})

test('StrictMode cleanup cannot turn an old play rejection into a paused hero', async () => {
  const render = mount(heroSource, visit(), 'HeroSlides', heroProps)
  const video = render().find((node) => node.type === 'video')
  const rejections = []
  let plays = 0
  video.props.ref({
    play: () => { plays++; return new Promise((_, reject) => rejections.push(reject)) },
    pause: () => {},
    currentTime: 0,
  })
  const playbackEffect = render.effects[3]
  const cleanup = playbackEffect()
  cleanup()
  const cleanupCurrent = playbackEffect()
  rejections[0](new Error('The play request was interrupted by a call to pause'))
  await Promise.resolve()
  assert.equal(plays, 2)
  assert.ok(render().some((node) => node.type === 'video'))
  cleanupCurrent()
})

test('a genuine autoplay rejection shows the hero image instead of a frozen frame', async () => {
  const render = mount(heroSource, visit(), 'HeroSlides', heroProps)
  const video = render().find((node) => node.type === 'video')
  video.props.ref({ play: () => Promise.reject(new Error('Autoplay blocked')), pause() {} })
  render.effects[3]()
  await Promise.resolve()
  const nodes = render()
  assert.ok(!nodes.some((node) => node.type === 'video'))
  assert.ok(nodes.some((node) => node.type === 'img' && node.props.src === '/poster.jpg'))
})

test('an admin video without its own image uses the hero fallback as its poster', () => {
  const nodes = mount(heroSource, visit(), 'HeroSlides', {
    ...heroProps, items: [{ id: 1, visible: true, video: '/admin.mp4' }],
  })()
  assert.equal(nodes.find((node) => node.type === 'video').props.poster, '/poster.jpg')
})

test('hero introduction ends into a looping video and does not repeat across home remounts', () => {
  const memory = visit()
  const render = mount(heroSource, memory, 'HeroSlides', heroProps)
  const video = render().find((node) => node.type === 'video')
  assert.ok(video)
  assert.ok(!video.props.loop)
  video.props.onEnded()
  assert.ok(render().find((node) => node.type === 'video').props.loop)
  assert.ok(!render().some((node) => node.props?.className === 'kh-hero-skip'))
  const revisited = mount(heroSource, memory, 'HeroSlides', heroProps)()
  assert.ok(revisited.find((node) => node.type === 'video').props.loop)
  assert.ok(!revisited.some((node) => node.props?.className === 'kh-hero-skip'))
  const fresh = mount(heroSource, visit(), 'HeroSlides', heroProps)()
  assert.ok(!fresh.find((node) => node.type === 'video').props.loop)
  assert.ok(fresh.some((node) => node.props?.className === 'kh-hero-skip'))
})

for (const action of ['skip', 'error']) {
  test(`hero ${action} does not repeat the introduction on a later home visit`, () => {
    const memory = visit()
    const render = mount(heroSource, memory, 'HeroSlides', heroProps)
    const nodes = render()
    if (action === 'skip')
      nodes.find((node) => node.props?.className === 'kh-hero-skip').props.onClick()
    else nodes.find((node) => node.type === 'video').props.onError()
    const revisited = mount(heroSource, memory, 'HeroSlides', heroProps)()
    assert.ok(!revisited.some((node) => node.props?.className === 'kh-hero-skip'))
    if (action === 'skip') assert.ok(revisited.find((node) => node.type === 'video').props.loop)
    else assert.ok(!revisited.some((node) => node.type === 'video'))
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


test('offscreen promo has no source and requests no preload', () => {
  const nodes = mount(homeSource, visit(), 'default')()
  const video = nodes.find(node => node.props?.className === 'kh-promo-video')
  assert.equal(video.props.src, undefined)
  assert.equal(video.props.preload, 'none')
})

test('only the active hero video receives a source', () => {
  const items = [1, 2].map(id => ({ id, visible: true, video: `/clip-${id}.mp4`, image: '/poster.jpg' }))
  const nodes = mount(heroSource, visit(), 'HeroSlides', { ...heroProps, items })()
  const videos = nodes.filter(node => node.type === 'video')
  assert.equal(videos[0].props.src, '/clip-1.mp4')
  assert.equal(videos[1].props.src, undefined)
  assert.equal(videos[1].props.preload, 'none')
})
