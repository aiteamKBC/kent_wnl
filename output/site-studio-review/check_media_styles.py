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



 page.goto('http://localhost:5173/ar/sets',wait_until='domcontentloaded')
 page.wait_for_selector('.kset-media')
 checks=[]
 for theme in ['light','dark']:
  page.evaluate('(theme)=>document.documentElement.dataset.theme=theme',theme)
  value=page.evaluate('''()=>{
   const root=document.createElement('div');document.getElementById('root').append(root);
   const selectors=['tile','kset-media','set-media','shop-card-media','piece-card-media','piece-types-img','set-album-stage','collection-cover-image','collection-detail-photo','collection-column-image','collection-feature-image','cart-line-image','order-v2-thumb','kcat-hero','kcat-piece-media'];
   const expected=getComputedStyle(document.documentElement).getPropertyValue('--kent-product-studio-image').trim();
   const result=selectors.map(cls=>{const el=document.createElement('div');el.className=cls;root.append(el);return {class:cls,bg:getComputedStyle(el).backgroundImage}});
   const crystal=document.createElement('div');crystal.className='tile';crystal.innerHTML='<div data-product-stage="crystal"></div>';root.append(crystal);
   const excluded=getComputedStyle(crystal).backgroundImage;
   root.remove();return {result,excluded,expected};
  }''')
  assert all('radial-gradient' in x['bg'] for x in value['result']),value
  assert value['excluded']!=value['result'][0]['bg'],value
  checks.append({'theme':theme,**value})
 (out/'selector-checks.json').write_text(json.dumps(checks,indent=2),encoding='utf8')
 print('All 15 shared media wrappers passed; crystal outer tiles excluded in both themes.',flush=True)
 b.close()
