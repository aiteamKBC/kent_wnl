import json, sys, re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT=Path.cwd(); OUT=ROOT/'output/global-canvas-review'; phase=sys.argv[1]
assets=json.loads((ROOT/'output/catalog-reference-20261227/assets.json').read_text('utf8'))
report={'phase':phase,'views':[],'errors':[],'asset_note':'Exact existing local product files served for unavailable remote photo URLs in QA only.'}
protected='.kh-set-media,.kh-piece-media,.kh-categories a,.kh-promo-card,.kh-signature,.kh-catalogue,.kh-hero,footer,.kh-materials,.kh-help .faq-v2 li'
with sync_playwright() as p:
 browser=p.chromium.launch()
 for theme in ['light','dark']:
  ctx=browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce')
  ctx.add_init_script(f"localStorage.setItem('kent-theme','{theme}')")
  ctx.add_cookies([{'name':'consent','value':'necessary','url':'http://localhost:5173'}])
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
  ctx.route('https://**supabase.co/**',asset)
  ctx.route('**/api/**',lambda r:r.continue_() if r.request.method=='GET' else r.abort())
  page=ctx.new_page(); page.on('pageerror',lambda e:report['errors'].append(str(e)))
  page.goto('http://localhost:5173/ar',wait_until='domcontentloaded')
  page.wait_for_selector('.kh-promo-card-photo img');page.evaluate('document.fonts.ready')
  if page.locator('.kh-promo-skip').count():page.locator('.kh-promo-skip').click()
  for width in [320,375,390,430,768,1024,1280,1440,1920]:
   page.set_viewport_size({'width':width,'height':1000});page.wait_for_timeout(120)
   data=page.evaluate('''selector=>({overflow:document.documentElement.scrollWidth>innerWidth,main:getComputedStyle(document.querySelector('#main')).background,strip:getComputedStyle(document.querySelector('.kh-service-band')).backgroundColor,stripText:getComputedStyle(document.querySelector('.kh-services a')).color,protected:[...document.querySelectorAll(selector)].map(e=>{const s=getComputedStyle(e);return {cls:e.className,w:e.offsetWidth,h:e.offsetHeight,bg:s.background,shadow:s.boxShadow,border:s.border,padding:s.padding,images:[...e.querySelectorAll('img')].map(i=>i.getAttribute('src'))}})})''',protected)
   report['views'].append({'route':'/ar','theme':theme,'width':width,**data})
   if width in [1440,390]:
    page.screenshot(path=str(OUT/f'{phase}-home-{width}-{theme}.png'),full_page=True)
    page.locator('.kh-service-band').screenshot(path=str(OUT/f'{phase}-strip-{width}-{theme}.png'))
  print(phase,theme,'home complete',flush=True)
  ctx.close()
 browser.close()
(OUT/f'{phase}.json').write_text(json.dumps(report,indent=2),encoding='utf8')
