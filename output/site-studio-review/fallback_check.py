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




 blocked=[]
 def fail(route):
  if route.request.resource_type=='image':blocked.append(route.request.url);route.abort()
  else:route.continue_()
 page.route('**/src/assets/home-studio/**',fail)
 page.goto('http://localhost:5173/ar/sets',wait_until='domcontentloaded')
 page.wait_for_selector('.kset-media img')
 page.wait_for_function("document.querySelectorAll('.kset-media img').length>=3 && [...document.querySelectorAll('.kset-media img')].slice(0,3).every(i=>!i.hasAttribute('data-studio-cutout')&&i.complete&&i.naturalWidth>0)",timeout=60000)
 assert blocked
 assert len(blocked)==len(set(blocked)),blocked
 report['fallback_passed']=True;report['blocked_derivative_requests']=len(blocked)
 (out/'fallback.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print('Shared renderer fallback passed, no repeated derivative requests.',flush=True)
 b.close()
