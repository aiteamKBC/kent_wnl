import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'
const exports = {}
runInNewContext(ts.transpileModule(readFileSync(new URL('../src/lib/setColors.ts',import.meta.url),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS}}).outputText,{exports,require:()=>({})})
const sets=['trust','silver','trust-black','trust-brown'].map((slug,i)=>({slug:slug+'-set',collection:{slug,color_family:'trust'},finishes:[{slug:['forest-green','silver','onyx-black','trust-brown'][i]}]}))
test('each Trust colour links to all four actual sets, with only itself current',()=>{
 for(const product of sets){
  const result=exports.setColors(product,sets)
  assert.equal(result.length,4)
  assert.deepEqual([...result.map(x=>x.slug)].sort(),sets.map(x=>x.slug).sort())
  assert.equal(result.filter(x=>x.current).length,1)
  assert.equal(result.find(x=>x.current).slug,product.slug)
 }
})
test('database families keep unrelated sets separate and work beyond the fallback',()=>{
 const own={slug:'other',collection:{slug:'other',color_family:'custom'},finishes:[{slug:'brown'}]}
 assert.equal(exports.setColors(own,sets).length,1)
 assert.equal(exports.setColors({...own,collection:{slug:'other'}},sets).length,1)
})
test('cached pre-migration Trust responses still include brown',()=>{
 const old=sets.map(s=>({...s,collection:{slug:s.collection.slug}}))
 for(const product of old)assert.equal(exports.setColors(product,old).length,4)
})

test('admin families include newly added colors and keep separate configurations distinct',()=>{
 const base={slug:'doba-set',is_full_set:true,collection:{slug:'doba',color_family:'doba'},finishes:[{slug:'black'}]}
 const silver={...base,slug:'silver-v2-set',collection:{slug:'silver-v2',color_family:'doba'},finishes:[{slug:'silver'}]}
 const special={...base,slug:'doba-clock-set',collection:{slug:'doba-clock',color_family:'doba-clock'}}
 const all=[base,silver,special]
 assert.deepEqual([...exports.setColors(base,all).map(x=>x.slug)].sort(),['doba-set','silver-v2-set'])
 assert.equal(exports.uniqueSetFamilies(all).length,2)
 const overridden={...sets[0],is_full_set:true,collection:{slug:'trust',color_family:'separate-edition'}}
 assert.equal(exports.setColors(overridden,sets).length,1)
})

test('main viewer colours target the selected piece, never the full set', () => {
 const setOptions=exports.setColors(sets[0],sets)
 const variants=sets.map(s=>({slug:s.slug.replace('-set','-desk-pad'),finish:s.finishes[0]}))
 const piece={slug:variants[0].slug,finish:variants[0].finish,color_variants:variants}
 const options=exports.viewerColors(setOptions,piece)
 assert.equal(options.length,4)
 assert.ok(options.every(c=>c.slug.endsWith('-desk-pad')))
 assert.equal(options.find(c=>c.current).slug,piece.slug)
 const black=variants[2]
 const changed=exports.viewerColors(setOptions,{...piece,slug:black.slug,finish:black.finish})
 assert.equal(changed.find(c=>c.current).slug,black.slug)
 assert.deepEqual([...exports.viewerColors(setOptions,undefined)], [...setOptions])
})

test('a piece without sibling colours cannot inherit full-set colours', () => {
 const piece={slug:'unique-holder',finish:{slug:'black'},finishes:[{slug:'black'}]}
 const options=exports.viewerColors(exports.setColors(sets[0],sets),piece)
 assert.equal(options.length,1)
 assert.equal(options[0].slug,'unique-holder')
})

test('colour positions stay identical across every set and selected piece', () => {
 const expected=['forest-green','silver','onyx-black','trust-brown']
 for (const selected of sets) {
  const options=exports.setColors(selected,[...sets].reverse())
  assert.deepEqual([...options.map(c=>c.finish.slug)],expected)
  const variants=options.map(c=>({slug:c.slug.replace('-set','-desk-pad'),finish:c.finish})).reverse()
  for (const variant of variants) {
   const piece={slug:variant.slug,finish:variant.finish,color_variants:variants}
   assert.deepEqual([...exports.viewerColors(options,piece).map(c=>c.finish.slug)],expected)
  }
 }
})
