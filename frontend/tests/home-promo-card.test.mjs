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
