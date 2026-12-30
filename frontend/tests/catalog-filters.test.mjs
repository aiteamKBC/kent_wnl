import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const source = ts.transpileModule(readFileSync(new URL('../src/pages/CatalogPage.tsx', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX } }).outputText

function page(state = 'success') {
  let params = new URLSearchParams('q=desk&page=3'), filters
  const retries = []
  const query = (kind, data) => ({ data: state === 'success' ? data : state === 'empty' ? [] : undefined,
    isPending: state === 'pending', isFetching: state === 'pending', isError: state === 'error',
    isSuccess: ['success', 'empty'].includes(state), refetch: () => retries.push(kind) })
  const jsx = (type, props) => ({ type, props })
  const mocks = {
    'react/jsx-runtime': { jsx, jsxs: jsx },
    'react-router-dom': { Link: 'Link', useNavigate: () => () => {}, useSearchParams: () => [params, next => { params = new URLSearchParams(next) }] },
    '@/lib/useLang': { useLang: () => 'en', lp: (_, path) => path },
    '@/lib/queries': {
      useCollections: () => query('collections', [{ slug: 'linora', name: 'Linora' }, { slug: 'trust', name: 'Trust' }]),
      useFinishes: () => query('finishes', [{ slug: 'walnut', name: 'Walnut', swatch_hex: '#654321' }]),
      useProductTypes: () => ({ data: [] }),
      useProducts: args => { filters = args; return { data: { count: 0, results: [] } } },
    },
  }
  const ctx = { exports: {}, URLSearchParams, require: name => mocks[name] ?? new Proxy({}, { get: (_, key) => key }) }
  runInNewContext(source, ctx)
  const render = () => {
    const nodes = []
    function walk(node) {
      if (Array.isArray(node)) return node.forEach(walk)
      if (!node || typeof node !== 'object') return
      nodes.push(node)
      walk(node.props?.children)
    }
    walk(ctx.exports.default())
    return nodes
  }
  return { render, retries, get params() { return params }, get filters() { return filters } }
}

test('all three catalog filters combine, clear and reset pagination while preserving search', () => {
  const ui = page()
  const inputs = () => ui.render().filter(n => n.type === 'input' && n.props.type === 'checkbox')
  assert.equal(ui.render().filter(n => n.type === 'details').length, 3)
  inputs()[0].props.onChange()
  assert.equal(ui.params.get('collection'), 'linora')
  assert.equal(ui.params.has('page'), false)
  inputs()[1].props.onChange()
  assert.equal(ui.params.get('collection'), 'linora,trust')
  inputs()[2].props.onChange()
  inputs()[3].props.onChange({ target: { checked: true } })
  inputs()[4].props.onChange({ target: { checked: true } })
  ui.render()
  assert.equal(ui.filters.collection, 'linora,trust')
  assert.equal(ui.filters.finish, 'walnut')
  assert.equal(ui.filters.personalizable, true)
  assert.equal(ui.filters.type, 'nameplates')
  assert.equal(ui.filters.q, 'desk')
  inputs()[0].props.onChange()
  inputs()[2].props.onChange()
  inputs()[3].props.onChange({ target: { checked: false } })
  inputs()[4].props.onChange({ target: { checked: false } })
  ui.render().find(n => n.type === 'Select').props.onChange({ target: { value: 'newest' } })
  ui.render()
  assert.equal(ui.filters.collection, 'trust')
  assert.equal(ui.filters.finish, undefined)
  assert.equal(ui.filters.personalizable, false)
  assert.equal(ui.filters.sort, 'newest')
  ui.render().find(n => n.props?.className === 'filter-reset').props.onClick()
  assert.equal(ui.params.toString(), '')
})

test('loading and empty dropdowns display a status instead of a blank panel', () => {
  for (const state of ['pending', 'empty']) {
    const nodes = page(state).render()
    assert.equal(nodes.filter(n => n.props?.role === 'status').length, 2)
    assert.equal(nodes.filter(n => n.props?.className === 'catalog-filter-options' && n.props['aria-busy'] === (state === 'pending')).length, 2)
  }
})

test('failed collection and finish requests both expose working retry actions', () => {
  const ui = page('error')
  const nodes = ui.render()
  assert.equal(nodes.filter(n => n.props?.role === 'alert').length, 2)
  nodes.filter(n => n.type === 'button' && n.props.children === 'Retry').forEach(n => n.props.onClick())
  assert.deepEqual(ui.retries, ['collections', 'finishes'])
})
