import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'
const exports={}
runInNewContext(ts.transpileModule(readFileSync(new URL('../src/lib/bookNavigation.ts',import.meta.url),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS}}).outputText,{exports})
for(const wide of [true,false])test(`Every PDF page appears once, with working boundaries and reverse navigation (${wide?'desktop':'mobile'})`,()=>{
 let page=0;const seen=[];const anchors=[]
 while(true){anchors.push(page);seen.push(...exports.bookPages(page,42,wide));const next=exports.turnBook(page,42,wide,1);if(next===page)break;page=next}
 assert.deepEqual(seen,Array.from({length:42},(_,i)=>i))
 for(const expected of anchors.slice(0,-1).reverse()){page=exports.turnBook(page,42,wide,-1);assert.equal(page,expected)}
 assert.equal(exports.turnBook(0,42,wide,-1),0)
})
test('Resizing keeps the selected page in the visible spread',()=>{for(let page=0;page<42;page++)assert.ok(exports.bookPages(page,42,true).includes(page))})
