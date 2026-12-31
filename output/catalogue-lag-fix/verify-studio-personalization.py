import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
rows=json.loads(Path('output/nameplate-audit/catalog.json').read_text(encoding='utf8'))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1440,'height':1000});errors=[];results=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 for r in rows:
  if r['slug']!='linora-set':continue
  if not r['personalizable']:continue
  page.goto('http://localhost:5173/ar/personalization?product='+r['slug'])
  canvas=page.locator('.signature-preview canvas');canvas.wait_for(timeout=60000)
  page.wait_for_function("document.querySelector('.signature-preview canvas')?.width>300")
  page.locator('input[name=engravingName]').fill('أحمد محمد')
  page.locator('input[name=engravingTitle]').fill('المدير العام')
  field=page.locator('fieldset').filter(has=page.locator('legend',has_text='لون اللوحة'))
  states=[]
  for color in ['ذهبي','فضي']:
   btn=field.get_by_role('button',name=color,exact=True);btn.click()
   assert btn.get_attribute('aria-pressed')=='true'
   page.wait_for_function("document.querySelector('.signature-preview canvas')?.getAttribute('aria-label').includes('المدير العام')")
   page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
   states.append(canvas.evaluate('(c)=>c.toDataURL()'))
  assert states[0]!=states[1],r['slug']
  results.append({'slug':r['slug'],'name_and_title':True,'gold_silver_differ':True})
  print(r['slug']+' OK',flush=True)
  if r['slug']=='linora-set':
   page.locator('.signature-preview').screenshot(path='output/studio-background-audit/linora-ui.png')
   page.set_viewport_size({'width':390,'height':844})
   canvas.screenshot(path='output/studio-background-audit/linora-mobile.png')
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   page.set_viewport_size({'width':1440,'height':1000})
 Path('output/studio-background-audit/ui-results.json').write_text(json.dumps({'results':results,'errors':errors},indent=2))
 assert not errors,errors
 b.close()
