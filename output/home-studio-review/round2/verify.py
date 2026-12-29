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

 for theme in ['light','dark']:
  page.add_init_script(f"localStorage.setItem('kent-theme','{theme}')")
  page.goto('http://localhost:5173/ar',wait_until='domcontentloaded')
  page.wait_for_selector('.kh-set-media img')
  page.wait_for_selector('[data-home-section=categories] img')
  page.wait_for_selector('[data-home-section=pieces] img')
  page.evaluate('document.fonts.ready')
  for width in [1440,390,320,375,430,768,1024,1280,1920]:
   page.set_viewport_size({'width':width,'height':1000})
   for section in page.locator('[data-home-section]').all():
    section.scroll_into_view_if_needed()
   page.locator('[data-home-section=categories]').scroll_into_view_if_needed()
   page.wait_for_function("document.querySelectorAll('[data-home-section=categories] img,[data-home-section=pieces] img,[data-home-section=sets] img').length===12 && [...document.querySelectorAll('[data-home-section=categories] img,[data-home-section=pieces] img,[data-home-section=sets] img')].every(i=>i.complete&&i.naturalWidth>0)",timeout=60000)
   page.wait_for_timeout(300)
   if width==1440:
    for key in ['sets','categories','pieces','crystal']:
     page.locator(f'[data-home-section="{key}"]').screenshot(path=str(out/f'final-{key}-{theme}.png'))
   page.evaluate('window.scrollTo(0,0)')
   if width in [1440,390]:
    page.screenshot(path=str(out/f'final-{width}-{theme}.png'),full_page=True)
   metrics=page.evaluate('''()=>({overflow:document.documentElement.scrollWidth>innerWidth,images:[...document.querySelectorAll('[data-home-section=sets] img,[data-home-section=categories] img,[data-home-section=pieces] img')].map(i=>({src:i.currentSrc,cutout:i.dataset.homeCutout,fit:getComputedStyle(i).objectFit,position:getComputedStyle(i).objectPosition,transform:getComputedStyle(i).transform,complete:i.complete&&i.naturalWidth>0})),cards:[...document.querySelectorAll('.kh-set,.kh-piece')].map(c=>({width:c.offsetWidth,height:c.offsetHeight}))})''')
   assert not metrics['overflow'], metrics
   assert len(metrics['images'])==12 and all(i['cutout']=='true' and i['fit']=='contain' and i['transform']=='none' and i['complete'] for i in metrics['images']),metrics
   report['views'].append({'width':width,'theme':theme,'all_target_images_loaded':True,**metrics})
   print('Final',width,theme,flush=True)
 (out/'final.json').write_text(json.dumps(report,indent=2),encoding='utf8');b.close()
