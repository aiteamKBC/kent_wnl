import json,sys,re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
ROOT=Path.cwd(); out=ROOT/'output/home-studio-review/round2'; phase='interaction'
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
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded')
 page.wait_for_selector('.kh-set-media img')
 page.wait_for_selector('[data-home-section=categories] img')
 page.wait_for_selector('[data-home-section=pieces] img')
 page.locator('[data-home-section="categories"]').scroll_into_view_if_needed()
 page.wait_for_function("[...document.querySelectorAll('[data-home-cutout]')].every(i=>i.complete&&i.naturalWidth)")
 api=[]
 page.on('request',lambda req:api.append(req.url) if '/api/' in req.url else None)
 for n in range(4):
  page.locator('.site-theme-toggle').evaluate('(button)=>button.click()')
  page.wait_for_timeout(150)
  assert page.evaluate("localStorage.getItem('kent-theme')===document.documentElement.dataset.theme")
 report['theme_toggles']=4; report['theme_api_requests']=api.copy()
 chosen=page.evaluate("localStorage.getItem('kent-theme')")
 page.reload(wait_until='domcontentloaded')
 assert page.locator('html').get_attribute('data-theme')==chosen
 report['theme_persisted']=True
 page.wait_for_selector('.kh-set-media img')
 page.wait_for_selector('[data-home-section=categories] img')
 page.wait_for_selector('[data-home-section=pieces] img')
 swatch=page.locator('.kh-swatch[aria-pressed]').first
 if swatch.count():
  swatch.click(); assert swatch.get_attribute('aria-pressed')=='true'
 report['product_links']=page.locator('.kh-set-media,.kh-piece > a:first-child,.kh-categories a').evaluate_all('(links)=>links.every(a=>a.getAttribute("href")?.startsWith("/ar/"))')
 media=page.locator('.kh-piece-media').first
 media.hover(); report['hover_visible']=media.locator('img').is_visible()
 (out/'interaction.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print('Interaction checks passed; testing fallback',flush=True)
 # Reject a new derivative request: verify one fallback to the existing source.
 page.route('**/src/assets/home-studio/**',lambda route:route.abort() if route.request.resource_type=='image' else route.continue_())
 page.reload(wait_until='domcontentloaded')
 page.locator('[data-home-section="categories"]').scroll_into_view_if_needed()
 page.wait_for_timeout(3000)
 print(page.locator('[data-home-section=categories] img').evaluate_all('(imgs)=>imgs.map(i=>({src:i.currentSrc,cutout:i.dataset.homeCutout,loaded:i.complete&&i.naturalWidth}))'),flush=True)
 page.wait_for_function("document.querySelectorAll('[data-home-section=categories] img').length===6 && [...document.querySelectorAll('[data-home-section=categories] img')].every(i=>!i.hasAttribute('data-home-cutout')&&i.complete&&i.naturalWidth)")
 report['derivative_fallback']=True
 (out/'interaction.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report),flush=True)
 b.close()
