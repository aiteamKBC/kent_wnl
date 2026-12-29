import json
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT=Path('output/catalog-cutout-review');report=[]
with sync_playwright() as p:
 b=p.chromium.launch()
 for theme in ['dark','light']:
  ctx=b.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce')
  ctx.add_init_script(f"localStorage.setItem('kent-theme','{theme}')")
  ctx.add_cookies([{'name':'consent','value':'necessary','url':'http://localhost:5173'}])
  ctx.route('**/api/**',lambda r:r.continue_() if r.request.method=='GET' else r.abort())
  page=ctx.new_page()
  def ready():
   page.wait_for_timeout(1800)
   page.evaluate("document.querySelectorAll('img').forEach(i=>i.loading='eager')")
   page.wait_for_function("[...document.querySelectorAll('img[data-studio-cutout],img[data-home-cutout]')].every(i=>i.complete&&i.naturalWidth>0)",timeout=20000)
  for route in ['sets','products/trust-black-set','products/lilac-brown-clock-set','products/leyenda-brown-oval-set']:
   page.goto('http://localhost:5173/ar/'+route,wait_until='domcontentloaded');page.wait_for_selector('#main img[data-studio-cutout]',timeout=30000);ready()
   page.screenshot(path=str(OUT/f"verified-{route.replace('/','-')}-{theme}.png"),full_page=True,animations='disabled')
   page.set_viewport_size({'width':390,'height':844});ready();page.screenshot(path=str(OUT/f"verified-{route.replace('/','-')}-mobile-{theme}.png"),full_page=True,animations='disabled')
   page.set_viewport_size({'width':1440,'height':1000})
   report.append({'theme':theme,'route':route,'opaque':page.locator('img[src*="products/reference-20261227"]').count()})
   if route=='products/trust-black-set':
    page.locator('.set-detail-album').click();page.wait_for_selector('.set-album-stage img');ready()
    for i in range(page.locator('.set-album-strip button').count()):
     page.locator('.set-album-strip button').nth(i).click();page.wait_for_function("document.querySelector('.set-album-stage img')?.complete&&document.querySelector('.set-album-stage img')?.naturalWidth>0")
     report.append({'theme':theme,'album_index':i,'src':page.locator('.set-album-stage img').get_attribute('src')})
    page.screenshot(path=str(OUT/f'verified-album-{theme}.png'),animations='disabled')
   print(theme,route,flush=True)
  ctx.close()
 b.close()
(OUT/'interactions.json').write_text(json.dumps(report,indent=2))
