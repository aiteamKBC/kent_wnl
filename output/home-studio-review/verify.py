import json,sys,re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
ROOT=Path.cwd(); out=ROOT/'output/home-studio-review'; phase=sys.argv[1] if len(sys.argv)>1 else 'before'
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
 for theme in ['light','dark']:
  page.add_init_script(f"localStorage.setItem('kent-theme','{theme}')")
  for width in ([1440,390] if phase=='before' else [320,375,390,430,768,1024,1280,1440,1920]):
   page.set_viewport_size({'width':width,'height':1000})
   page.goto('http://localhost:5173/ar',wait_until='domcontentloaded')
   page.wait_for_selector('.kh-set-media img',timeout=60000)
   for section in page.locator('[data-home-section]').all():
    section.scroll_into_view_if_needed(); page.wait_for_timeout(120)
   page.wait_for_timeout(1800)
   page.evaluate('window.scrollTo(0,0)')
   view=page.evaluate('''()=>({width:innerWidth,theme:document.documentElement.dataset.theme,overflow:document.documentElement.scrollWidth>innerWidth,canvas:getComputedStyle(document.querySelector('.kent-home')).background,images:[...document.querySelectorAll('[data-home-section="sets"] img,[data-home-section="categories"] img,[data-home-section="pieces"] img')].map(i=>({src:i.currentSrc,loaded:i.complete&&i.naturalWidth>0,visibility:getComputedStyle(i).visibility,filter:getComputedStyle(i).filter,blend:getComputedStyle(i).mixBlendMode})),sections:[...document.querySelectorAll('[data-home-section]')].map(s=>({key:s.dataset.homeSection,width:s.offsetWidth,height:s.offsetHeight,background:getComputedStyle(s).background}))})''')
   report['views'].append(view)
   if width in [1440,390]:
    page.screenshot(path=str(out/f'{phase}-{width}-{theme}.png'),full_page=True)
   if width==1440:
    for key in ['sets','categories','pieces','crystal','hero','signature']:
     page.locator(f'[data-home-section="{key}"]').screenshot(path=str(out/f'{phase}-{key}-{theme}.png'))
   print(phase,width,theme,'overflow',view['overflow'],'images',sum(i['loaded'] for i in view['images']),flush=True)
 (out/f'{phase}.json').write_text(json.dumps(report,indent=2),encoding='utf8'); b.close()
