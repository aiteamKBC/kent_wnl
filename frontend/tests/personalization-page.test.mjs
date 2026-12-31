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

function page(query = '', products = {}, candidates = [], fee = null, snapshotFails = false) {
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
    '@/lib/useEngravingFonts': {
      useEngravingFonts: (_, title) => ({ styles: title === 'unsupported-for-naskh' ? ['ruqaa'] : ['naskh', 'ruqaa'] }),
    },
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
    '@/lib/nameplateDecoration': { NAMEPLATE_ORNAMENTS: [{ id: 'cad-01', width: 10, height: 2, paths: [] }], ornamentPath: () => '' },
    '@/lib/nameplate': {
      DEFAULT_ENGRAVING: 'naskh',
      NAMEPLATE_PHOTO: { src: '/sample.webp' },
      engravingFont: () => ({ ar: 'Naskh' }),
      nameplateSnapshot: async (...args) => {
        snapshots.push(args)
        return snapshotFails ? null : { name: 'nameplate-preview.png' }
      },
    },
    '@/lib/format': { formatPrice: String },
    '@/lib/shop': { cartLineFor: (product) => product.price == null ? null : ({ slug: product.slug, unitPrice: product.price }) },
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
test('changing the title blocks submission until an explicit compatible choice', async () => {
  const app = page('name=Ahmed')
  app.nodes().find(n => n.props?.name === 'engravingTitle').props.onChange({ target: { value: 'unsupported-for-naskh' } })
  app.render()
  assert.equal(app.find('FontPicker').props.value, 'naskh')
  assert.equal(app.custom().props.disabled, true)
  app.find('form').props.onSubmit({ preventDefault() {} })
  assert.equal(app.quotes.length, 0)
  app.find('FontPicker').props.onChange('ruqaa')
  app.render()
  assert.equal(app.custom().props.disabled, false)
  app.find('form').props.onSubmit({ preventDefault() {} })
  await new Promise(setImmediate)
  assert.equal(app.quotes[0].requestDetails.style, 'ruqaa')
})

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

test('generic customization asks for a set and never previews or attaches a lifestyle sample', async () => {
  const random = product('random', true)
  const app = page('name=Ahmed', { random }, [random])
  assert.equal(app.preview(), undefined)
  assert.ok(app.nodes().some(node => node.props?.children === 'Choose your set'))
  app.find('form').props.onSubmit({ preventDefault() {} })
  await new Promise(setImmediate)
  assert.equal(app.quotes[0].product, undefined)
  assert.equal(app.quotes[0].requestDetails.nameplate_product, '')
  assert.equal(app.quotes[0].requestDetails.nameplate_image, '')
  assert.equal(app.snapshots.length, 0)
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

test('logo and signature keep the name fields and lettering in their preview', () => {
  const app = page('product=set&name=Mona', { set: product('set'), 'set-plate': product('set-plate', true) })
  app
    .nodes()
    .find((node) => node.type === 'button' && node.props.children === 'Signature')
    .props.onClick()
  app.render()
  assert.equal(app.preview().props.name, 'Mona')
  assert.equal(app.preview().props.title, '')
  assert.ok(app.nodes().find((node) => node.props?.name === 'engravingName'))
})

test('name and logo are submitted together; signature tab is preserved', async () => {
  const app = page('name=Mona')
  app.find('RequestFiles').props.onChange([{ name: 'logo.svg' }])
  app.render()
  app.find('form').props.onSubmit({ preventDefault() {} })
  await new Promise(setImmediate)
  assert.equal(app.quotes[0].requestDetails.mode, 'name')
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

test('set engraving is free despite configured fees; custom notes go with the purchase request', async () => {
  const products = { set: product('set'), 'set-plate': product('set-plate', true) }
  products.set.price = 100
  const app = page('product=set&name=Ahmed&qty=2', products, [], 25)
  app.find('form').props.onSubmit({ preventDefault() {} })
  await new Promise(setImmediate)
  assert.equal(app.quotes[0].requestDetails.nameplate_product, 'set-plate')
  assert.equal(app.quotes[0].quantity, 2)
  assert.equal(app.quotes[0].purchaseIntent, true)
  assert.equal(app.navigations.length, 0)
  const custom = page('product=set&name=Ahmed', products, [], 25)
  custom.find('textarea').props.onChange({ target: { value: 'Logo in corner' } })
  custom.render()
  custom.find('form').props.onSubmit({ preventDefault() {} })
  await new Promise(setImmediate)
  assert.equal(custom.added.length, 0)
  assert.equal(custom.quotes[0].requestDetails.notes, 'Logo in corner')
  assert.equal(custom.quotes[0].requestDetails.intent, 'purchase')
  assert.equal(custom.quotes[0].purchaseIntent, true)
})

test('buy submits the correct set with its plate, title, font and color without waiting for prices', async () => {
  const products = { set: product('set'), 'set-plate': product('set-plate', true) }
  products.set.price = 100
  const app = page('product=set&name=Ahmed&qty=2&engraving=silver', products, [], 0)
  app.nodes().find((node) => node.props?.name === 'engravingTitle').props.onChange({ target: { value: 'Director' } })
  app.find('FontPicker').props.onChange('ruqaa')
  app.render()
  const buy = app.nodes().find((node) => node.props?.className?.includes('signature-buy'))
  assert.equal(buy.props.type, 'submit')
  app.find('form').props.onSubmit({ preventDefault() {} })
  await new Promise(setImmediate)
  const request = app.quotes[0]
  assert.equal(request.product.slug, 'set')
  assert.equal(request.quantity, 2)
  assert.equal(request.requestDetails.nameplate_product, 'set-plate')
  assert.equal(request.requestDetails.nameplate_image, '/set-plate.webp')
  assert.equal(request.requestDetails.line1, 'Ahmed')
  assert.equal(request.requestDetails.line2, 'Director')
  assert.equal(request.requestDetails.style, 'ruqaa')
  assert.equal(request.requestDetails.engraving, 'silver')
  assert.equal(request.requestDetails.intent, 'purchase')
  assert.equal(app.navigations.length, 0)
  assert.equal(app.added.length, 0)
})

test('free engraving cannot purchase an ambiguous set nameplate or an empty name', () => {
  const set = product('set')
  set.components.push({ slug: 'other-plate', product_type: 'nameplates' })
  const app = page('product=set&name=Ahmed', { set, 'set-plate': product('set-plate', true) }, [], 0)
  assert.equal(app.preview(), undefined)
  const empty = page('product=set', { set: product('set'), 'set-plate': product('set-plate', true) }, [], 0)
  empty.find('form').props.onSubmit({ preventDefault() {} })
  assert.equal(empty.added.length, 0)
})

test('full proof is saved separately from all three logos and receives the same files as the preview', async () => {
  const products = { set: product('set'), 'set-plate': product('set-plate', true) }
  const app = page('product=set&name=Ahmed', products)
  const files = [{ name: 'one.png' }, { name: 'two.svg' }, { name: 'three.jpg' }]
  app.find('RequestFiles').props.onChange(files)
  app.render()
  assert.equal(app.preview().props.logos, files)
  app.find('form').props.onSubmit({ preventDefault() {} })
  await new Promise(setImmediate)
  assert.equal(app.snapshots[0][6], files)
  assert.equal(app.quotes[0].files, files)
  assert.equal(app.quotes[0].personalizationPreview.name, 'nameplate-preview.png')
})

test('failed full proof cannot silently create a request missing its plate or logo', async () => {
  const products = { set: product('set'), 'set-plate': product('set-plate', true) }
  const app = page('product=set&name=Ahmed', products, [], null, true)
  app.find('form').props.onSubmit({ preventDefault() {} })
  await new Promise(setImmediate)
  app.render()
  assert.equal(app.quotes.length, 0)
  assert.ok(app.nodes().some((node) => node.props?.role === 'alert'))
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


test('plate color, ornament and font size reach both preview and submitted design', async () => {
  const app = page('product=set&name=Ahmed', { set: product('set'), 'set-plate': product('set-plate', true) })
  const buttons = () => app.nodes().filter(n => n.type === 'button')
  buttons().find(n => n.props.children === 'Silver').props.onClick()
  app.render()
  app.nodes().find(n => n.props?.name === 'fontScale').props.onChange({ target: { value: '120' } })
  app.render()
  buttons().find(n => n.props.children?.some?.(child => child?.type === 'svg')).props.onClick()
  app.render()
  assert.equal(app.preview().props.options.plate_color, 'silver')
  assert.equal(app.preview().props.options.font_scale, 1.2)
  assert.equal(app.preview().props.options.ornament, 'cad-01')
  app.find('form').props.onSubmit({ preventDefault() {} })
  await new Promise(setImmediate)
  assert.equal(app.snapshots[0][7].ornament, 'cad-01')
  assert.equal(app.quotes[0].requestDetails.font_scale, '1.2')
  assert.equal(app.quotes[0].requestDetails.plate_color, 'silver')
})
