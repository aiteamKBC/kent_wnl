import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

// Exercise the real page's event handlers and rendered props without a browser/WebGL.
const source = ts.transpileModule(
  readFileSync(new URL('../src/components/product/SetDetail.tsx', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX } },
).outputText

function page(product) {
  const state = []
  let cursor = 0
  const jsx = (type, props) => ({ type, props })
  const mocks = {
    'react/jsx-runtime': { jsx, jsxs: jsx, Fragment: 'Fragment' },
    react: {
      useState(initial) {
        const i = cursor++
        if (!(i in state)) state[i] = typeof initial === 'function' ? initial() : initial
        return [state[i], value => { state[i] = value }]
      },
      useMemo: fn => fn(),
      useRef: () => ({ current: null }),
    },
    'react-i18next': { useTranslation: () => ({ t: key => key }) },
    'react-router-dom': { Link: 'Link', useNavigate: () => () => {}, useSearchParams: () => [new URLSearchParams()] },
    '@/lib/useLang': { useLang: () => 'en', lp: (_lang, path) => path },
    '@/lib/studioImages': { studioImageUrl: source => source, studioImage: image => image },
    '@/lib/homeContent': { useHomeContent: () => ({ block: () => null }) },
    '@/lib/setColors': { useSetColors: () => [], useAllSets: () => ({}), viewerColors: (colors) => colors ?? [] },
    '@/lib/setConfigurations': { configurationOptions: () => [] },
    '@/lib/shop': { cartLineFor: () => null, selectionCartLineFor: () => null, setTitle: p => p.name },
    '@/lib/useCartToggle': { useCartToggle: () => ({ inCart: false }) },
    '@/stores/cart': { useCart: () => () => {} },
    '@/stores/quote': { useQuote: () => () => {} },
    '@/lib/format': { cx: (...args) => args.filter(Boolean).join(' '), formatNumber: String },
    '@/lib/useInlineColor': { useInlineColor: () => ({ selected: null, busy: false, error: false, select: () => {}, reset: () => {} }) },
  }
  const context = { exports: {}, URLSearchParams, require: name => mocks[name] ?? new Proxy({}, { get: (_target, key) => key }) }
  runInNewContext(source, context)
  return () => {
    cursor = 0
    const nodes = []
    function walk(node) {
      if (Array.isArray(node)) return node.forEach(walk)
      if (!node || typeof node !== 'object') return
      nodes.push(node)
      walk(node.props?.children)
    }
    walk(context.exports.SetDetail({ product }))
    return {
      media: nodes.find(n => n.type === 'ProductMedia').props,
      button: nodes.find(n => n.props?.className === 'k-btn k-btn-outline set-detail-3d').props,
      piece: i => nodes.filter(n => n.props?.piece)[i].props,
      back: () => nodes.find(n => n.type === 'button' && n.props.children?.includes?.('Show the full set')).props.onClick(),
    }
  }
}

test('set and piece selections show photos first; the shared 3D button keeps the selected model', () => {
  const image = slug => ({ id: slug, src: `${slug}.jpg`, renditions: {} })
  const pieces = ['tray', 'pens', 'no-model'].map(slug => ({ slug, name: slug, image: image(slug), model_3d: slug === 'no-model' ? null : `${slug}.glb`, quantity: 1 }))
  const product = { slug: 'set', name: 'Set', model_3d: 'set.glb', finishes: [], images: [image('set')], images_by_finish: {}, components: pieces }
  const render = page(product)
  let ui = render()
  assert.equal(ui.media.view, 'photos')
  ui.button.onClick()
  ui = render()
  assert.equal(ui.media.view, '3d')
  assert.equal(ui.media.product.model_3d, 'set.glb')
  for (const i of [0, 1, 0]) {
    ui.piece(i).onShow()
    ui = render()
    assert.equal(ui.media.view, 'photos')
    assert.equal(ui.media.images[0].src, pieces[i].image.src)
    ui.button.onClick()
    ui = render()
    assert.equal(ui.media.view, '3d')
    assert.equal(ui.media.product.model_3d, pieces[i].model_3d)
  }
  ui.piece(2).onShow()
  ui = render()
  assert.equal(ui.media.view, 'photos')
  assert.equal(ui.button.disabled, true)
  assert.equal(ui.media.product.model_3d, null)
  ui.back()
  ui = render()
  assert.equal(ui.media.view, 'photos')
  assert.equal(ui.media.product.model_3d, 'set.glb')
  assert.equal(ui.button.disabled, false)
})
