import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const source = ts.transpileModule(
  readFileSync(new URL('../src/components/home/HomePromoCard.tsx', import.meta.url), 'utf8'),
  {
    compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX },
  },
).outputText

function render({
  lang = 'ar',
  hidden = false,
  corporate = { show: true },
  onReplay = () => {},
  preferProductDetails = false,
  section,
  product,
} = {}) {
  const jsx = (type, props) => ({ type, props })
  const mocks = {
    'react/jsx-runtime': { jsx, jsxs: jsx },
    'react-router-dom': { Link: 'Link' },
    'lucide-react': { Play: 'Play', ArrowLeft: 'ArrowLeft', ArrowRight: 'ArrowRight' },
    '@/lib/assets': { assetUrl: (path) => path },
    '@/lib/studioImages': { studioImageUrl: (src) => src },
    '@/assets/product-cutouts/trust-olive-promo-4834ae7a.webp': { __esModule: true, default: 'reviewed-olive.webp' },
    '@/lib/useLang': { useLang: () => lang, lp: (l, path) => `/${l}${path}` },
    '@/lib/homeContent': {
      useHomeContent: () => ({
        block: () => section,
        url: (value, fallback) => value || fallback,
      }),
    },
    '@/lib/shop': { setImage: (p) => p.image, setTitle: (p) => p.name },
  }
  const context = { exports: {}, require: (name) => mocks[name] ?? {} }
  runInNewContext(source, context)
  const lead = product ?? {
    slug: 'kardian-dimentio-set',
    name: 'Kardian Dimentio',
    subtitle: '11 pieces',
    image: { src: 'small.jpg', renditions: { large: 'large.jpg' } },
  }
  const root = context.exports.HomePromoCard({ lead, corporate, hidden, onReplay, preferProductDetails })
  const nodes = []
  function walk(node) {
    if (Array.isArray(node)) return node.forEach(walk)
    if (!node || typeof node !== 'object') return
    nodes.push(node)
    walk(node.props?.children)
  }
  walk(root)
  return { root, nodes }
}

test('selected replacement keeps photo, copy and destination consistent despite older promo content', () => {
  const { nodes } = render({
    preferProductDetails: true,
    product: {
      slug: 'brown-walnut-set', name: 'Brown walnut', subtitle: '11-piece office set',
      image: { src: 'walnut.jpg', renditions: { large: 'walnut-large.jpg' } },
    },
    section: {
      title: 'Previous set', subtitle: 'Previous description', image: 'previous.jpg',
      button_url: '/ar/products/previous-set',
      items: [{ visible: true, image: 'old-feature.jpg', title: 'Old title', body: 'Old copy', url: '/ar/old' }],
    },
  })
  assert.equal(nodes.find((n) => n.type === 'img').props.src, 'walnut-large.jpg')
  assert.equal(nodes.find((n) => n.type === 'h2').props.children, 'Brown walnut')
  assert.ok(nodes.some((n) => n.type === 'p' && n.props.children === '11-piece office set'))
  assert.equal(nodes.find((n) => n.props?.className === 'kh-promo-card-discover').props.to, '/ar/products/brown-walnut-set')
})

for (const lang of ['ar', 'en']) {
  test(`joined promo retains product, institutional and replay actions in ${lang}`, () => {
    let replays = 0
    const { root, nodes } = render({ lang, onReplay: () => replays++ })
    assert.equal(root.props.hidden, false)
    assert.equal(root.props.children.filter(Boolean).length, 3)
    assert.deepEqual(
      nodes.filter((n) => n.type === 'Link').map((n) => n.props.to),
      [`/${lang}/products/kardian-dimentio-set`, `/${lang}/corporate`],
    )
    nodes.find((n) => n.type === 'button').props.onClick()
    assert.equal(replays, 1)
    assert.equal(
      nodes.find((n) => n.props?.className === 'kh-promo-card-feature').props.dir,
      lang === 'ar' ? 'rtl' : 'ltr',
    )
  })
}
test('photo stays mounted and loads while the card is hidden during the video', () => {
  const { root, nodes } = render({ hidden: true })
  assert.equal(root.props.hidden, true)
  const image = nodes.find((n) => n.type === 'img')
  assert.equal(image.props.src, 'large.jpg')
  assert.equal(image.props.loading, 'eager')
  assert.equal(
    nodes.some((n) => n.type === 'video'),
    false,
  )
})
test('institutional visibility setting is respected', () => {
  const { root, nodes } = render({ corporate: { show: false } })
  assert.match(root.props.className, /product-only/)
  assert.equal(nodes.filter((n) => n.type === 'Link').length, 1)
})

test('olive promo uses only its reviewed original or rendition identity', () => {
  for (const photo of [
    'https://cdn.test/products/reference-20261227/4834ae7ac36238db589954530c056ccd.jpg',
    'https://cdn.test/renditions/products/reference-20261227/4834ae7ac36238db589954530c056ccd/large.webp?v=1',
  ]) {
    const { nodes } = render({
      preferProductDetails: true,
      product: { slug: 'trust-set', name: 'Trust olive', image: { src: photo, renditions: {} } },
    })
    const image = nodes.find((node) => node.type === 'img')
    assert.equal(image.props.src, 'reviewed-olive.webp')
    assert.equal(image.props['data-promo-cutout'], 'true')
    assert.equal(nodes.find((node) => node.props?.className === 'kh-promo-card-discover').props.to, '/ar/products/trust-set')
  }
  const { nodes } = render({
    preferProductDetails: true,
    product: { slug: 'trust-set', name: 'Trust olive', image: { src: 'replacement.jpg', renditions: {} } },
  })
  assert.equal(nodes.find((node) => node.type === 'img').props.src, 'replacement.jpg')
})

test('failed olive derivative restores the original frame once without an error loop', () => {
  const photo = '/products/reference-20261227/4834ae7ac36238db589954530c056ccd.jpg'
  const { nodes } = render({
    preferProductDetails: true,
    product: { slug: 'trust-set', name: 'Trust olive', image: { src: photo, renditions: {} } },
  })
  const image = nodes.find((node) => node.type === 'img')
  let current = image.props.src
  let writes = 0
  const removed = []
  const target = {
    getAttribute: () => current,
    removeAttribute: (name) => removed.push(name),
    set src(value) { current = value; writes++ },
  }
  image.props.onError({ currentTarget: target })
  image.props.onError({ currentTarget: target })
  assert.equal(current, photo)
  assert.equal(writes, 1)
  assert.deepEqual(removed, ['data-promo-cutout'])
})
