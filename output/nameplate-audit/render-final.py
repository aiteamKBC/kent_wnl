import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
out=Path('output/nameplate-audit');out.mkdir(exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1440,'height':1000})
 page.goto('http://localhost:5173/ar/personalization')
 page.locator('h1').wait_for(timeout=60000)
 rows=json.loads((out/'catalog.json').read_text(encoding='utf8'))
 (out/'catalog.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps([{k:r.get(k) for k in ['slug','personalizable','plates']}|{'face':bool(r.get('face'))} for r in rows],ensure_ascii=False),flush=True)
 ready=[r for r in rows if r.get('face')]
 unique={r['plates'][0]:r for r in ready}
 page.evaluate('''()=>{document.body.innerHTML='<main id="audit" style="background:#f0e9df;color:#201810;padding:20px;display:grid;grid-template-columns:repeat(3,1fr);gap:12px"></main>'}''')
 results=[]
 for slug,r in unique.items():
  result=page.evaluate('''async r=>{
 const {renderNameplate}=await import('/src/lib/nameplate.ts');
 const holder=document.createElement('section');holder.style.cssText='background:white;padding:12px';
 holder.innerHTML='<h2 style="font:16px sans-serif">'+r.plates[0]+'</h2>';
 document.querySelector('#audit').append(holder);
 const statuses=[];
 for(const color of ['original','gold','silver']){
 const canvas=await renderNameplate(color==='original'?'':'أحمد محمد',color==='original'?'':'المدير العام','classic',r.source,r.source,'black',[],{plate_color:color});
 statuses.push(Boolean(canvas));
 if(canvas){canvas.style.cssText='display:block;width:100%;height:auto';holder.append(canvas)}
 }return {slug:r.slug,plate:r.plates[0],rendered:statuses};
 }''',r)
  results.append(result)
  print(slug,result['rendered'],flush=True)
 for start in range(0,len(unique),6):
  page.evaluate('(start)=>[...document.querySelectorAll("#audit>section")].forEach((e,i)=>e.style.display=i>=start&&i<start+6?"block":"none")',start)
  page.screenshot(path=str(out/f'plates-{start}.png'),full_page=True)
 (out/'rendered.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
 b.close()
