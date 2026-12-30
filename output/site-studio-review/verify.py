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


 cases=[('office','/ar/office-setup','[data-product-studio]'),('sets','/ar/sets','.kset-media'),('products','/ar/products','.catalog-product-card'),('detail','/ar/products/velora-set','.set-detail'),('catalogue','/ar/catalogue','.kcat-hero'),('crystal','/ar/crystal','.kc-card-media'),('personalization','/ar/personalization','.nameplate-photo')]
 for theme in ['light','dark']:
  page.add_init_script(f"localStorage.setItem('kent-theme','{theme}')")
  for name,url,selector in cases:
   page.goto('http://localhost:5173'+url,wait_until='domcontentloaded')
   try: page.wait_for_selector(selector,timeout=25000)
   except Exception: pass
   page.evaluate('document.fonts.ready')
   page.wait_for_timeout(700)
   for width in ([1440] if phase=='before' else [1440,390]):
    page.set_viewport_size({'width':width,'height':1000})
    page.wait_for_timeout(200)
    metrics=page.evaluate('''()=>({overflow:document.documentElement.scrollWidth>innerWidth,media:[...document.querySelectorAll('.kset-media,[data-product-stage],.set-album-stage,.tile,.kc-card-media,.nameplate-photo')].slice(0,20).map(e=>({class:e.className,stage:e.dataset.productStage,bg:getComputedStyle(e).backgroundImage,color:getComputedStyle(e).backgroundColor,width:e.offsetWidth,height:e.offsetHeight,cutouts:[...e.querySelectorAll('img[data-studio-cutout]')].map(i=>({transform:getComputedStyle(i).transform,blend:getComputedStyle(i).mixBlendMode,fit:getComputedStyle(i).objectFit}))}))})''')
    report['views'].append({'route':name,'theme':theme,'width':width,**metrics})
    page.screenshot(path=str(out/f'{phase}-{name}-{width}-{theme}.png'))
    print(phase,name,width,theme,flush=True)
 (out/f'{phase}.json').write_text(json.dumps(report,indent=2),encoding='utf8');b.close()
