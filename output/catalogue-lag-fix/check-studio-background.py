import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
out=Path('output/catalogue-lag-fix')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1280,'height':1000})
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://localhost:5173/ar')
 page.locator('.kh-set-media').first.wait_for(timeout=60000)
 expected=page.locator('.kh-set-media').first.evaluate('(e)=>getComputedStyle(e).backgroundImage')
 assert 'radial-gradient' in expected
 for route,selector in [('sets','[data-product-stage="set"]'),('products','[data-product-stage="accessory"]'),('products/linora-set','.piece-card-media')]:
  page.goto('http://localhost:5173/ar/'+route)
  page.locator(selector).first.wait_for(timeout=60000)
  values=page.locator(selector).evaluate_all('(els)=>els.map(e=>getComputedStyle(e).backgroundImage)')
  assert all(x==expected for x in values),(route,values)
  assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
  if route=='sets': page.screenshot(path=str(out/'sets-home-background.png'),full_page=True)
  if route=='products/linora-set':
   for extra in ['.set-reference-thumbnails > button','.set-detail-gallery .tile']:
    assert page.locator(extra).first.evaluate('(e)=>getComputedStyle(e).backgroundImage')==expected
   page.set_viewport_size({'width':390,'height':900})
   page.screenshot(path=str(out/'set-background-mobile.png'),full_page=True)
  print('matched home background:',route,len(values),flush=True)
 page.goto('http://localhost:5173/ar/crystal')
 page.locator('.kc-card-media').first.wait_for(timeout=60000)
 before=page.locator('.kc-card-media').evaluate_all('(els)=>els.map(e=>({image:getComputedStyle(e).backgroundImage,color:getComputedStyle(e).backgroundColor}))')
 page.evaluate("[...document.styleSheets].forEach(s=>{if(s.ownerNode?.getAttribute('data-vite-dev-id')?.includes('catalog-studio-background.css')) s.disabled=true})")
 after=page.locator('.kc-card-media').evaluate_all('(els)=>els.map(e=>({image:getComputedStyle(e).backgroundImage,color:getComputedStyle(e).backgroundColor}))')
 assert before==after
 print('crystal backgrounds unchanged',flush=True)
 page.evaluate("localStorage.setItem('kent-theme','light')")
 page.goto('http://localhost:5173/ar/sets')
 page.locator('[data-product-stage="set"]').first.wait_for(timeout=60000)
 assert 'radial-gradient' in page.locator('[data-product-stage="set"]').first.evaluate('(e)=>getComputedStyle(e).backgroundImage')
 print('light mode gradient verified; browser errors:',errors,flush=True)
 assert not errors
 b.close()
