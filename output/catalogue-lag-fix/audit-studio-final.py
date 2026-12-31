import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
out=Path('output/studio-background-audit/final');out.mkdir(exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1440,'height':950})
 page.goto('http://localhost:5173/ar/personalization?product=linora-set');page.locator('.signature-preview canvas').wait_for(timeout=60000)
 page.evaluate("document.documentElement.dataset.theme='dark'")
 page.locator('.signature-preview').screenshot(path=str(out/'linora-preview.png'))
 results=page.evaluate('''async()=>{
 const rows=await Promise.all(['linora-nameplate','lilac-brown-letter-holder-clock','leyenda-pens','leyenda-black-pens','leyenda-brown-pens','quadrad-letter-opener'].map(async s=>await(await fetch('/api/products/'+s+'/?lang=ar')).json()));
 const reactModule=await import('/node_modules/.vite/deps/react.js');const React=reactModule.default??reactModule;
 const dom=await import('/node_modules/.vite/deps/react-dom_client.js');const {createRoot}=dom.default??dom;
 const {CatalogImage}=await import('/src/components/product/CatalogImage.tsx');
 const {stageAttributes,productStage}=await import('/src/lib/productPresentation.ts');
 const products=rows.filter(p=>['set','accessory'].includes(productStage(p)));
 document.querySelector('#main').style.display='none';
 const host=document.createElement('main');host.id='audit-media';host.style.cssText='display:grid;grid-template-columns:repeat(4,1fr);gap:12px;padding:15px';document.querySelector('#root').append(host);
 createRoot(host).render(React.createElement(React.Fragment,null,...products.map(p=>React.createElement('section',{'data-slug':p.slug},React.createElement('small',null,p.slug),React.createElement('div',{...stageAttributes(p,p.image),style:{height:220,display:'flex',alignItems:'center',justifyContent:'center'}},React.createElement(CatalogImage,{src:p.image?.renditions?.large??p.image?.src,alt:p.name,style:{maxWidth:'82%',maxHeight:'80%',objectFit:'contain'}}))))));
 return products.map(p=>({slug:p.slug,type:p.product_type,full:p.is_full_set}));}''')
 page.wait_for_function("document.querySelectorAll('#audit-media img').length>0 && [...document.querySelectorAll('#audit-media img')].every(i=>i.complete && i.naturalWidth && i.getAttribute('aria-busy')!=='true')",timeout=120000)
 audit=page.evaluate("""()=>[...document.querySelectorAll('#audit-media section')].map(s=>({slug:s.dataset.slug,bg:getComputedStyle(s.querySelector('[data-product-stage]')).backgroundImage,filter:getComputedStyle(s.querySelector('img')).filter,src:s.querySelector('img').currentSrc}))""")
 (out/'products.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
 print('Products',len(audit),'backgrounds',len(set(x['bg'] for x in audit)),flush=True)
 page.evaluate("()=>[...document.querySelectorAll('*')].filter(e=>getComputedStyle(e).position==='fixed').forEach(e=>e.style.visibility='hidden')")
 for i in range(0,len(audit),16):
  page.evaluate('(n)=>[...document.querySelectorAll("#audit-media section")].forEach((e,i)=>e.style.display=i>=n&&i<n+16?"block":"none")',i)
  page.locator('#audit-media').screenshot(path=str(out/f'products-{i}.png'))
 page.evaluate("document.documentElement.dataset.theme='light'")
 light=page.evaluate("[...document.querySelectorAll('#audit-media [data-product-stage]')].map(s=>getComputedStyle(s).backgroundImage)")
 print('Light backgrounds',len(set(light)),flush=True)
 b.close()



