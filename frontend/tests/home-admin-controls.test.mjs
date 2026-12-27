import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'
import * as React from 'react'
import * as jsx from 'react/jsx-runtime'
import { renderToStaticMarkup } from 'react-dom/server'

function load(file, blocks) {
  const source = ts.transpileModule(readFileSync(new URL(file, import.meta.url), 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX },
  }).outputText
  const context = { exports: {}, require(name) {
    if (name === 'react') return React
    if (name === 'react/jsx-runtime') return jsx
    if (name.endsWith('homeContent')) return { useHomeContent: () => ({ block: key => blocks[key], url: x => x }) }
    return { Link: 'a' }
  } }
  runInNewContext(source, context)
  return context.exports
}

test('each home section follows its own admin order without swapping sections', () => {
  const { HomeLayout } = load('../src/components/home/HomeBlock.tsx', {
    signature: { order: 1 }, categories: { order: 3 }, catalogue: { order: 2 },
  })
  const html = renderToStaticMarkup(jsx.jsx(HomeLayout, { children: ['categories', 'signature', 'catalogue'].map(key => jsx.jsx('section', { blockKey: key, children: key }, key)) }))
  assert.ok(html.indexOf('>signature<') < html.indexOf('>catalogue<'))
  assert.ok(html.indexOf('>catalogue<') < html.indexOf('>categories<'))
})

test('home block honors admin image changes and visibility', () => {
  const blocks = { story: { image: '/admin-new.jpg' } }
  const { HomeBlock } = load('../src/components/home/HomeBlock.tsx', blocks)
  const render = () => renderToStaticMarkup(jsx.jsx(HomeBlock, { blockKey: 'story', children: jsx.jsx('img', { src: '/default.jpg', alt: '' }) }))
  assert.match(render(), /admin-new.jpg/)
  blocks.story.visible = false
  assert.equal(render(), '')
})
