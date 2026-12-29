import json,sys,re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
ROOT=Path.cwd(); out=ROOT/'output/site-studio-review'; phase=sys.argv[1] if len(sys.argv)>1 else 'before'
assets=json.loads((ROOT/'output/catalog-reference-20261227/assets.json').read_text('utf8'))
report={'phase':phase,'asset_mode':'Existing local original photographs served in browser only for unavailable external assets','views':[],'errors':[]}
with sync_playwright() as p:
 b=p.chromium.launch(); context=b.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce')
 def asset(route):
  path=urlsplit(route.request.url).path
  match=re.search(r'(products/reference-20261227/[a-f0-9]+)',path)
  if match and (entry:=assets.get(match[1]+'.jpg')):
   route.fulfill(path=entry['path'],content_type='image/jpeg'); return
  for bucket in ['kent-assets/','kent-public/']:
   if bucket in path:
    file=ROOT/'frontend/public'/path.split(bucket,1)[1]
    if file.is_file(): route.fulfill(path=str(file)); return
  route.continue_()
 context.route('https://**supabase.co/**',asset)
 context.route('**/api/**',lambda r:r.continue_() if r.request.method=='GET' else r.abort())
 page=context.new_page(); page.on('pageerror',lambda e:report['errors'].append(str(e)))

 context.add_cookies([{'name':'consent','value':'necessary','url':'http://localhost:5173'}])




 line={'key':'studio-qa','slug':'velora-desk-pad','name':'QA local product','collection':'Velora','finish':None,'image':'/products/reference-20261227/5d87488c2ace193e066b57b0c0e196fb.jpg','unitPrice':100,'qty':1,'purchasable':True}
 fixture=json.dumps({'state':{'lines':[line]},'version':0})
 context.add_init_script('localStorage.setItem("kent-cart",'+json.dumps(fixture)+')')
 for theme in ['light','dark']:
  page.add_init_script(f"localStorage.setItem('kent-theme','{theme}')")
  for name,url,selector in [('cart','/ar/cart','.cart-line-image'),('checkout','/ar/checkout','.checkout-items .tile')]:
   page.goto('http://localhost:5173'+url,wait_until='domcontentloaded')
   page.wait_for_selector(selector,timeout=30000)
   page.wait_for_function("document.querySelector('img[data-studio-cutout]')?.naturalWidth>0")
   style=page.locator(selector).first.evaluate('(el)=>({background:getComputedStyle(el).backgroundImage,width:el.offsetWidth,height:el.offsetHeight})')
   assert 'radial-gradient' in style['background'],style
   report['views'].append({'route':name,'theme':theme,**style})
   page.screenshot(path=str(out/f'after-{name}-{theme}.png'))
 (out/'commerce.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print('Isolated local cart and checkout media passed; no submissions.',flush=True)
 b.close()
