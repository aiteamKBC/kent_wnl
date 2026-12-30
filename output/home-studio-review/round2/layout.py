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
 page.wait_for_selector('.kh-categories img')
 page.locator('#home-sets').scroll_into_view_if_needed()
 print(page.locator('.kh-set-media,.kh-piece-media').evaluate_all('(els)=>els.map(e=>({w:e.offsetWidth,h:e.offsetHeight,aspect:getComputedStyle(e).aspectRatio,min:getComputedStyle(e).minHeight,align:getComputedStyle(e).alignSelf,imgHeight:getComputedStyle(e.querySelector("img")).height}))'),flush=True)
 print(page.locator('.kh-categories').inner_text(),flush=True)
 b.close()
