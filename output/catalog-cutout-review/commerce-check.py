import json
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT=Path('output/catalog-cutout-review');details=json.loads((OUT/'live-details.json').read_text());report=[]
product=next(x for x in details if x['slug']=='trust-black-set')
line={'key':'trust-black-set::','slug':product['slug'],'name':product['name'],'collection':'Trust','finish':None,'image':product['image']['src'],'unitPrice':None,'qty':1,'purchasable':False}
with sync_playwright() as p:
 b=p.chromium.launch()
 for theme in ['dark','light']:
  ctx=b.new_context(viewport={'width':1280,'height':900},reduced_motion='reduce');ctx.add_cookies([{'name':'consent','value':'necessary','url':'http://localhost:5173'}])
  ctx.add_init_script('localStorage.setItem("kent-cart",'+json.dumps(json.dumps({'state':{'lines':[line]},'version':0}))+');localStorage.setItem("kent-theme",'+json.dumps(theme)+')')
  ctx.route('**/api/**',lambda r:r.continue_() if r.request.method=='GET' else r.abort());page=ctx.new_page()
  for route in ['cart','checkout']:
   page.goto('http://localhost:5173/ar/'+route,wait_until='domcontentloaded');page.wait_for_selector('img[data-studio-cutout]');page.wait_for_timeout(1000)
   report.append({'theme':theme,'route':route,'images':page.locator('img[data-studio-cutout]').evaluate_all('(els)=>els.map(i=>({src:i.src,loaded:i.complete&&i.naturalWidth>0}))')});page.screenshot(path=str(OUT/f'verified-{route}-{theme}.png'))
  page.goto('http://localhost:5173/ar/products/trust-black-set',wait_until='domcontentloaded');page.wait_for_selector('.set-detail-album');page.locator('.set-detail-album').click();page.wait_for_selector('.set-album-stage img[data-studio-cutout]');page.wait_for_timeout(2000)
  report.append({'theme':theme,'route':'album','background':page.locator('.set-album-stage').evaluate('(e)=>getComputedStyle(e).backgroundImage'),'thumbnail':page.locator('.set-album-strip button').first.evaluate('(e)=>getComputedStyle(e).backgroundImage')})
  page.screenshot(path=str(OUT/f'verified-album-{theme}.png'),animations='disabled')
  ctx.close();print(theme,'commerce and album complete',flush=True)
 b.close()
(OUT/'commerce-check.json').write_text(json.dumps(report,indent=2))
