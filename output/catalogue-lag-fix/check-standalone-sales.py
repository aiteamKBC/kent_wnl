import sys,os
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
expected={'marron-serving-box','handmade-gold-nameplate','handmade-brown-nameplate'}
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1280,'height':1000})
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 data=page.request.get('http://localhost:5173/api/products/?standalone_only=1&pieces_only=1&lang=ar').json()
 assert {x['slug'] for x in data['results']}==expected
 for route,selector in [('', '#home-pieces .catalog-info-link'),('products','.catalog-info-link')]:
  page.goto('http://localhost:5173/ar/'+route)
  page.locator(selector).first.wait_for(timeout=60000)
  found=page.locator(selector).evaluate_all('(els)=>els.map(e=>e.getAttribute("href").split("?")[0].split("/").pop())')
  assert set(found)==expected,found
  if route=='products':
   assert page.locator('.catalog-tools').count()==0
   page.screenshot(path='output/catalogue-lag-fix/standalone-only-catalog.png',full_page=True)
  print(route or 'home','only three approved pieces',flush=True)
 page.goto('http://localhost:5173/ar/products/handmade-gold-nameplate')
 page.locator('.set-detail-cart').wait_for(timeout=60000)
 cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
 if cookie.count():cookie.click()
 page.locator('.set-detail-cart').click()
 line=page.evaluate("JSON.parse(localStorage.getItem('kent-cart')).state.lines[0]")
 assert line['slug']=='handmade-gold-nameplate' and line['purchasable'] and line['unitPrice']==2500,line
 page.locator('.set-detail-cart').click()
 page.locator('.set-detail-buy').click()
 page.wait_for_url('**/ar/checkout')
 for slug in ['marron-serving-box','handmade-brown-nameplate']:
  detail=page.request.get('http://localhost:5173/api/products/'+slug+'/?lang=ar').json()
  assert detail['sold_individually'] and detail['dimensions']
  if slug=='marron-serving-box': assert detail['price'] is None
 page.goto('http://localhost:5173/ar/products/linora-set')
 page.locator('.piece-card').first.wait_for(timeout=60000)
 assert page.locator('.piece-card').count()==10
 assert page.locator('.piece-card .set-detail-cart').count()==0
 page.locator('.set-detail-info > .set-detail-actions > .set-detail-cart').wait_for(timeout=60000)
 page.goto('http://localhost:5173/ar/products/linora-tissue-box')
 page.locator('h1').wait_for(timeout=60000)
 assert page.locator('.set-detail-cart, .set-detail-buy').count()==0
 print('Names: cart and checkout passed; dimensions and pending price preserved; full set keeps 10 pieces and set purchase; component-only purchase hidden',flush=True)
 assert not errors,errors
 b.close()
