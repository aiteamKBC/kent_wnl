import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'

const source = ts.transpileModule(
  readFileSync(new URL('../src/pages/PersonalizationPage.tsx', import.meta.url), 'utf8'),
  {
    compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX },
  },
).outputText

function page(query = '', products = {}, candidates = [], fee = null) {
  const jsx = (type, props) => ({ type, props })
  const state = []
  let index = 0
  const quotes = [],
    snapshots = [],
    added = [],
    navigations = []
  const cart = { add: (...args) => added.push(args), lines: [], closeDrawer() {} }
  const useCart = Object.assign((fn) => fn(cart), {
    getState: () => cart,
    setState: (data) => Object.assign(cart, data),
  })
  const mocks = {
    'react/jsx-runtime': { jsx, jsxs: jsx },
    react: {
      useId: () => 'font',
      useState: (initial) => {
        const i = index++
        if (!(i in state)) state[i] = typeof initial === 'function' ? initial() : initial
        return [
          state[i],
          (value) => {
            state[i] = value
          },
        ]
      },
    },
    'react-router-dom': {
      Link: 'Link',
      Navigate: 'Navigate',
      useNavigate: () => (url) => navigations.push(url),
      useSearchParams: () => [new URLSearchParams(query)],
    },
    '@/lib/useLang': { useLang: () => 'en', lp: (lang, path = '') => `/${lang}${path}` },
    '@/lib/queries': {
      useProduct: (slug) => ({ data: products[slug] }),
      useProducts: () => ({ data: { results: candidates } }),
      useCollection: () => ({}),
      useSettings: () => ({
        data: {
          home: { sections: [{ key: 'signature', image: '/home-plate.webp' }] },
          site: { personalization_fee: fee },
        },
      }),
    },
    '@/lib/nameplate': {
      DEFAULT_ENGRAVING: 'naskh',
      NAMEPLATE_PHOTO: { src: '/sample.webp' },
      engravingFont: () => ({ ar: 'Naskh' }),
      nameplateSnapshot: async (...args) => {
        snapshots.push(args)
        return null
      },
    },
    '@/lib/format': { formatPrice: String },
    '@/lib/shop': { cartLineFor: (product) => ({ slug: product.slug, unitPrice: 100 }) },
    '@/stores/quote': { useQuote: (fn) => fn({ openQuote: (data) => quotes.push(data) }) },
    '@/stores/cart': { useCart, MAX_QTY: 99, lineKey: () => 'designed' },
    '@/components/product/NameplatePhoto': { NameplatePhoto: 'NameplatePhoto' },
    '@/components/product/FontPicker': { FontPicker: 'FontPicker' },
    '@/components/ui/RequestFiles': { RequestFiles: 'RequestFiles' },
  }
  const context = { exports: {}, URLSearchParams, require: (name) => mocks[name] ?? {} }
  runInNewContext(source, context)
  let nodes
  function render() {
    index = 0
    nodes = []
    function walk(node) {
      if (Array.isArray(node)) return node.forEach(walk)
      if (!node || typeof node !== 'object') return
      nodes.push(node)
      walk(node.props?.children)
    }
    walk(context.exports.default())
  }
  render()
  return {
    render,
    quotes,
    snapshots,
    added,
    navigations,
    find: (type) => nodes.find((node) => node.type === type),
    custom: () => nodes.find((node) => node.props?.className?.includes('signature-custom-submit')),
    preview: () => nodes.find((node) => node.type === 'NameplatePhoto'),
    nodes: () => nodes,
  }
}
function product(slug, plate = false) {
  return {
    slug,
    name: slug,
    collection: { slug: 'collection' },
    product_type: plate ? 'nameplates' : 'sets',
    is_full_set: !plate,
    is_personalizable: true,
    finishes: [{ slug: 'brown', name: 'Brown' }],
    components: plate ? [] : [{ slug: `${slug}-plate`, product_type: 'nameplates' }],
    images_by_finish: {},
    images: [],
    image: plate ? { src: `/${slug}.webp`, renditions: {} } : null,
  }
}

test('home customization stays on the home photo despite catalog results and records that image', async () => {
  const random = product('random', true)
  const app = page('name=Ahmed', { random }, [random])
  assert.equal(app.preview().props.src, '/home-plate.webp')
  assert.equal(app.preview().props.productPhoto, false)
  app.find('form').props.onSubmit({ preventDefault() {} })
  await new Promise(setImmediate)
  assert.equal(app.quotes[0].product, undefined)
  assert.equal(app.quotes[0].requestDetails.nameplate_product, '')
  assert.equal(app.quotes[0].requestDetails.nameplate_image, '/home-plate.webp')
  assert.equal(app.snapshots[0][4], '/home-plate.webp')
})

test('selected set preserves its plate, finish, quantity, name, title and lettering in quote', async () => {
  const set = product('set'),
    plate = product('set-plate', true)
  const app = page('product=set&name=Ahmed&finish=brown&qty=3', { set, 'set-plate': plate })
  assert.equal(app.preview().props.src, '/set-plate.webp')
  app
    .nodes()
    .find((node) => node.props?.name === 'engravingTitle')
    .props.onChange({ target: { value: 'Director' } })
  app.find('FontPicker').props.onChange('ruqaa')
  app.render()
  app.find('form').props.onSubmit({ preventDefault() {} })
  await new Promise(setImmediate)
  const quote = app.quotes[0]
  assert.equal(quote.product.slug, 'set')
  assert.equal(quote.finish.slug, 'brown')
  assert.equal(quote.quantity, 3)
  assert.equal(quote.requestDetails.nameplate_product, 'set-plate')
  assert.equal(quote.requestDetails.line2, 'Director')
  assert.equal(quote.requestDetails.style, 'ruqaa')
})

test('missing set photo never substitutes the home or another set photo', () => {
  const app = page('product=set', { set: product('set') }, [product('other', true)])
  assert.equal(app.preview(), undefined)
})

test('a new set nameplate is blank and clearing the name restores the blank preview', () => {
  const app = page('product=set', { set: product('set'), 'set-plate': product('set-plate', true) })
  assert.equal(app.preview().props.name, '')
  assert.equal(app.preview().props.title, '')
  app
    .nodes()
    .find((node) => node.props?.name === 'engravingName')
    .props.onChange({ target: { value: 'Mona' } })
  app.render()
  assert.equal(app.preview().props.name, 'Mona')
  app
    .nodes()
    .find((node) => node.props?.name === 'engravingName')
    .props.onChange({ target: { value: '' } })
  app.render()
  assert.equal(app.preview().props.name, '')
})

test('virtual-keyboard input updates the preview and survives another field changing', () => {
  const app = page('product=set', { set: product('set'), 'set-plate': product('set-plate', true) })
  const field = (name) => app.nodes().find((node) => node.props?.name === name)
  field('engravingName').props.onInput({ currentTarget: { value: 'حبيبة' } })
  app.render()
  assert.equal(app.preview().props.name, 'حبيبة')
  field('engravingTitle').props.onInput({ currentTarget: { value: 'Director' } })
  app.render()
  assert.equal(field('engravingName').props.value, 'حبيبة')
  assert.equal(app.preview().props.name, 'حبيبة')
  assert.equal(app.preview().props.title, 'Director')
  field('engravingName').props.onInput({ currentTarget: { value: '' } })
  app.render()
  assert.equal(app.preview().props.name, '')
})

test('logo and signature modes do not retain name lettering in their preview', () => {
  const app = page('name=Mona')
  app
    .nodes()
    .find((node) => node.type === 'button' && node.props.children === 'Signature')
    .props.onClick()
  app.render()
  assert.equal(app.preview().props.name, '')
  assert.equal(app.preview().props.title, '')
})

test('bespoke files without a name open a valid logo request; signature tab is preserved', async () => {
  const app = page()
  app.find('RequestFiles').props.onChange([{ name: 'logo.svg' }])
  app.render()
  await app.custom().props.onClick()
  await new Promise(setImmediate)
  assert.equal(app.quotes[0].requestDetails.mode, 'logo')
  assert.equal(app.quotes[0].files[0].name, 'logo.svg')
  app
    .nodes()
    .find((node) => node.type === 'button' && node.props.children === 'Signature')
    .props.onClick()
  app.render()
  app.find('form').props.onSubmit({ preventDefault() {} })
  await new Promise(setImmediate)
  assert.equal(app.quotes[1].requestDetails.mode, 'signature')
})

test('purchase keeps engraving; custom notes instead go to quotation without being discarded', async () => {
  const products = { set: product('set'), 'set-plate': product('set-plate', true) }
  const app = page('product=set&name=Ahmed&qty=2', products, [], 25)
  app.find('form').props.onSubmit({ preventDefault() {} })
  assert.equal(app.added[0][0].personalization.nameplate_product, 'set-plate')
  assert.equal(app.added[0][0].unitPrice, 125)
  assert.equal(app.added[0][1], 2)
  assert.equal(app.navigations[0], '/en/checkout')
  const custom = page('product=set&name=Ahmed', products, [], 25)
  custom.find('textarea').props.onChange({ target: { value: 'Logo in corner' } })
  custom.render()
  custom.find('form').props.onSubmit({ preventDefault() {} })
  await new Promise(setImmediate)
  assert.equal(custom.added.length, 0)
  assert.equal(custom.quotes[0].requestDetails.notes, 'Logo in corner')
})

if (process.env.PERSONALIZATION_CATALOG_FIXTURE) {
  test('every live catalog set previews and submits its own nameplate', async () => {
    const products = JSON.parse(readFileSync(process.env.PERSONALIZATION_CATALOG_FIXTURE, 'utf8'))
    const sets = Object.values(products).filter((p) => p.is_full_set)
    assert.equal(sets.length, 19)
    for (const set of sets) {
      const plate = set.components.find(
        (p) => p.product_type === 'nameplates' || p.slug === 'leyenda-letter-holder',
      )
      const app = page(`product=${set.slug}&name=Test`, products)
      assert.equal(app.preview().props.productPhoto, true, set.slug)
      app.find('form').props.onSubmit({ preventDefault() {} })
      await new Promise(setImmediate)
      assert.equal(app.quotes[0].product.slug, set.slug)
      assert.equal(app.quotes[0].requestDetails.nameplate_product, plate.slug)
      assert.equal(app.snapshots[0][3], app.preview().props.src)
    }
  })
}
