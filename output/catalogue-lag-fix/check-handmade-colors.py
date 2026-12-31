import sys,os
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1280,'height':1000})
 for route,scope in [('', '#home-pieces'),('products','.catalog-results')]:
  page.goto('http://localhost:5173/ar/'+route)
  cards=page.locator(scope+' .catalog-reference-card')
  cards.first.wait_for(timeout=60000)
  assert cards.count()==2,cards.count()
  card=cards.filter(has=page.locator('a[href*="handmade-"]')).first
  assert card.locator('.catalog-info-swatches button').count()==2
  cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
  if cookie.count():cookie.click()
  photos=[]
  for color in ['brown','gold']:
   data=page.request.get('http://localhost:5173/api/products/handmade-'+color+'-nameplate/?lang=ar').json()
   option=next(x for x in data['color_variants'] if x['slug']=='handmade-'+color+'-nameplate')
   card.get_by_role('button',name=option['finish']['name'],exact=True).click()
   page.wait_for_function('(slug)=>document.querySelector("'+scope+' a.catalog-info-link[href*=handmade]").href.includes(slug)','handmade-'+color+'-nameplate') if False else None
   page.wait_for_timeout(1500)
   page.wait_for_function('(slug)=>[...document.querySelectorAll("'+scope+' .catalog-info-link")].some(e=>e.href.includes(slug))',arg='handmade-'+color+'-nameplate')
   assert card.locator('h3').inner_text()=='حامل اسم هاند ميد فاخر'
   photos.append(card.locator('img').first.get_attribute('src'))
  assert photos[0]!=photos[1]
  print(route or 'home','two cards; gold/brown photos and detail links verified',flush=True)
 page.locator('.catalog-reference-card').filter(has=page.locator('a[href*="handmade-"]')).first.locator('.catalog-info-link').click()
 page.wait_for_url('**/products/handmade-gold-nameplate*')
 page.locator('.set-detail-cart').wait_for(timeout=60000)
 page.locator('.set-detail-cart').click()
 line=page.evaluate("JSON.parse(localStorage.getItem('kent-cart')).state.lines[0]")
 assert line['slug']=='handmade-gold-nameplate' and line['unitPrice']==2500,line
 print('Selected gold variant correctly added to cart',flush=True)
 b.close()
