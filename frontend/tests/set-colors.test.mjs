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
