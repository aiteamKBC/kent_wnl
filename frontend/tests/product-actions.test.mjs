import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'
import * as jsx from 'react/jsx-runtime'
import { renderToStaticMarkup } from 'react-dom/server'
const source = ts.transpileModule(readFileSync(new URL('../src/components/product/ActionGate.tsx', import.meta.url), 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX } }).outputText
function render(data, group, action) {
  const context = { exports: {}, require: name => name === 'react/jsx-runtime' ? jsx : { useSettings: () => ({ data }) } }
  runInNewContext(source, context)
  return renderToStaticMarkup(jsx.jsx(context.exports.ActionGate, { group, action, children: jsx.jsx('button', { children: 'action' }) }))
}
test('hidden controls are absent from the rendered DOM independently across groups', () => {
  for (const group of ['sets', 'pieces', 'crystals']) for (const action of ['buy', 'cart', 'model_3d', 'personalize']) {
    const data = { site: { product_actions: { [group]: { [action]: false } } } }
    assert.equal(render(data, group, action), '')
    const other = group === 'sets' ? 'pieces' : 'sets'
    assert.match(render(data, other, action), /<button/)
  }
})
test('no flash before settings load; old payloads preserve existing buttons', () => {
  assert.equal(render(undefined, 'sets', 'cart'), '')
  assert.match(render({ site: {} }, 'sets', 'cart'), /<button/)
})
