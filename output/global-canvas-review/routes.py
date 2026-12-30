import json,re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
ROOT=Path.cwd(); OUT=ROOT/'output/global-canvas-review'
assets=json.loads((ROOT/'output/catalog-reference-20261227/assets.json').read_text('utf8'))
report={'routes':[],'errors':[],'interactions':{},'notes':['Remote original photos mapped to identical local originals in QA only. Non-GET API calls blocked.']}
with sync_playwright() as p:
 b=p.chromium.launch()
 for theme in ['light','dark']:
  ctx=b.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce')
  ctx.add_init_script(f"if (!localStorage.getItem('kent-theme')) localStorage.setItem('kent-theme','{theme}')")
  ctx.add_cookies([{'name':'consent','value':'necessary','url':'http://localhost:5173'}])
  def asset(route):
   path=urlsplit(route.request.url).path
   match=re.search(r'(products/reference-20261227/[a-f0-9]+)',path)
   if match and (entry:=assets.get(match[1]+'.jpg')):
    route.fulfill(path=entry['path'],content_type='image/jpeg');return
   for bucket in ['kent-assets/','kent-public/']:
    if bucket in path:
     file=ROOT/'frontend/public'/path.split(bucket,1)[1]
     if file.is_file():route.fulfill(path=str(file));return
   route.continue_()
  ctx.route('https://**supabase.co/**',asset)
  ctx.route('**/api/**',lambda r:r.continue_() if r.request.method=='GET' else r.abort())
  page=ctx.new_page();page.on('pageerror',lambda e:report['errors'].append({'url':page.url,'error':str(e)}))
  page.goto('http://localhost:5173/ar',wait_until='domcontentloaded');page.wait_for_selector('.kh-service-band')
  collections=page.request.get('http://localhost:5173/api/collections/?lang=ar').json()
  crystals=page.request.get('http://localhost:5173/api/crystal/?lang=ar').json()
  collection=collections[0]['slug'] if collections else 'missing-collection'
  crystal=crystals[0]['slug'] if crystals else 'missing-crystal'
  paths=['','collections',f'collections/{collection}','sets','office-setup','products','products/velora-set','personalization','corporate','about','contact','catalogue','showroom','crystal',f'crystal/{crystal}','cart','checkout','checkout/result','orders','legal/privacy','legal/shipping-returns','legal/terms','missing-page','products?q=zzzz-no-such-product','products?type=desk-pad']
  for lang in ['ar','en']:
   for path in paths:
    url=f'/{lang}'+('/'+path if path else '')
    page.goto('http://localhost:5173'+url,wait_until='domcontentloaded')
    page.wait_for_selector('#main'); page.wait_for_timeout(400)
    for width in [1440,390]:
     page.set_viewport_size({'width':width,'height':1000})
     data=page.evaluate('''()=>{const e=document.querySelector('#main'),s=getComputedStyle(e);return {base:s.backgroundColor,image:s.backgroundImage,repeat:s.backgroundRepeat,size:s.backgroundSize,attachment:s.backgroundAttachment,overflow:document.documentElement.scrollWidth>innerWidth,dir:document.documentElement.dir,canvas:e.classList.contains('kent-store-canvas'),bodyBefore:getComputedStyle(document.body,'::before').content,children:[...e.children].map(n=>({tag:n.tagName,bg:getComputedStyle(n).backgroundColor}))}}''')
     report['routes'].append({'url':url,'theme':theme,'width':width,**data})
    page.set_viewport_size({'width':1440,'height':1000})
    if lang=='ar' and path in ['products','products/velora-set','cart','about']:
     page.evaluate('document.fonts.ready');page.wait_for_timeout(800)
     page.screenshot(path=str(OUT/f'{path.replace("/","-")}-{theme}.png'),full_page=True)
   (OUT/'routes.json').write_text(json.dumps(report,indent=2),encoding='utf8')
   print(theme,lang,'routes complete',flush=True)
  page.goto('http://localhost:5173/en/personalization',wait_until='domcontentloaded')
  page.wait_for_selector('#main input');field=page.locator('#main input:not([type=file]):not([type=radio]):not([type=checkbox])').first
  field.fill('Canvas QA');old_url=page.url
  for _ in range(4):
   toggle=page.locator('button').filter(has=page.locator('svg.lucide-sun,svg.lucide-moon')).first
   toggle.click();page.wait_for_timeout(80)
  report['interactions'][theme]={'route_preserved':page.url==old_url,'form_preserved':field.input_value()=='Canvas QA','theme_restored':page.evaluate('document.documentElement.dataset.theme')==theme}
  page.reload(wait_until='domcontentloaded');page.wait_for_selector('#main')
  report['interactions'][theme]['refresh_persistence']=page.evaluate('document.documentElement.dataset.theme')==theme
  # Real SPA navigation followed by browser back/forward.
  link=page.locator('header a[href="/en/sets"]').first
  if link.count():
   link.click();page.wait_for_url('**/en/sets');page.go_back();page.wait_for_url('**/en/personalization');page.go_forward();page.wait_for_url('**/en/sets')
   report['interactions'][theme]['back_forward']=True
  ctx.close()
 b.close()
(OUT/'routes.json').write_text(json.dumps(report,indent=2),encoding='utf8')
