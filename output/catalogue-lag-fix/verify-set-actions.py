import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
out=Path('output/set-actions');out.mkdir(exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1440,'height':1000});errors=[];results=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 for slug in ['linora-set','trust-black-set','leyenda-black-crystal-set']:
  page.goto('http://localhost:5173/ar/products/'+slug)
  page.locator('.set-detail-personalize').wait_for(timeout=60000)
  page.locator('.set-detail-3d').wait_for()
  for width,theme in [(1440,'dark'),(390,'dark'),(390,'light')]:
   page.set_viewport_size({'width':width,'height':1000});page.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
   controls=page.locator('.set-detail-actions');controls.scroll_into_view_if_needed()
   result=controls.evaluate('''e=>{const a=[...e.querySelectorAll('button.k-btn,a.k-btn')];return a.map(x=>({text:x.textContent.trim(),disabled:x.disabled??false,rect:x.getBoundingClientRect().toJSON(),border:getComputedStyle(x).borderWidth,bg:getComputedStyle(x).backgroundColor,details:!!x.closest('details')}))}''')
   assert len(result)==4,result
   assert all(x['rect']['width']>100 and x['rect']['height']>=44 and not x['details'] for x in result),result
   assert abs(result[0]['rect']['y']-result[1]['rect']['y'])<2,result
   assert abs(result[2]['rect']['y']-result[3]['rect']['y'])<2,result
   assert result[2]['border']=='1px' and result[3]['border']=='1px'
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   results.append({'slug':slug,'width':width,'theme':theme,'buttons':result})
   page.evaluate("()=>[...document.querySelectorAll('*')].filter(e=>getComputedStyle(e).position==='fixed').forEach(e=>e.style.visibility='hidden')")
   if slug=='linora-set':controls.screenshot(path=str(out/f'actions-{width}-{theme}.png'))
  page.set_viewport_size({'width':1440,'height':1000})
  link=page.locator('a.set-detail-personalize')
  if link.count():assert 'product='+slug in link.get_attribute('href')
  view=page.locator('.set-detail-3d')
  if view.is_enabled():
   view.click();page.locator('model-viewer').wait_for(timeout=60000)
   assert view.get_attribute('aria-pressed')=='true'
   print(slug+' direct 3D mounted',flush=True)
  print(slug+' layout OK',flush=True)
 (out/'results.json').write_text(json.dumps({'results':results,'errors':errors},ensure_ascii=False,indent=2),encoding='utf8')
 assert not errors,errors
 b.close()

