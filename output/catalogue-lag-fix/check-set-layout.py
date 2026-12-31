import sys, os, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'runtime'))
from playwright.sync_api import sync_playwright
out=Path(__file__).parent
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1280,'height':1000})
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 result=page.request.get('http://localhost:5173/api/products/?type=full-sets&group_colors=1&page_size=48&lang=ar').json()
 print('sets', [x['slug'] for x in result['results']])
 slug=next((x['slug'] for x in result['results'] if 'linora' in x['slug']),result['results'][0]['slug'])
 for width in [1280,390]:
  page.set_viewport_size({'width':width,'height':1000})
  page.goto(f'http://localhost:5173/ar/products/{slug}',wait_until='domcontentloaded')
  page.locator('.set-reference .piece-card').first.wait_for(timeout=60000)
  cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
  if cookie.count():cookie.click()
  page.wait_for_function("[...document.querySelectorAll('.set-detail-gallery img')].every(i=>i.complete&&i.naturalWidth)",timeout=60000)
  page.screenshot(path=str(out/f'set-layout-{width}.png'),full_page=True)
  print(width,page.evaluate("""()=>({overflow:document.documentElement.scrollWidth>innerWidth,cards:document.querySelectorAll('.piece-card').length,columns:getComputedStyle(document.querySelector('.piece-grid')).gridTemplateColumns,hero:document.querySelector('.set-detail-hero').getBoundingClientRect().height})"""))
 page.set_viewport_size({'width':1280,'height':1000})
 for item in result['results']:
  detail=page.request.get(f"http://localhost:5173/api/products/{item['slug']}/?lang=ar").json()
  page.goto(f"http://localhost:5173/ar/products/{item['slug']}",wait_until='domcontentloaded')
  page.locator('.set-reference').wait_for(timeout=60000)
  assert page.locator('.piece-card').count()==len(detail['components']),item['slug']
  assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),item['slug']
  print('contents verified',item['slug'],len(detail['components']),flush=True)
 page.goto(f'http://localhost:5173/ar/products/{slug}',wait_until='domcontentloaded')
 page.locator('.set-reference-thumbnails button').nth(1).click(timeout=60000)
 page.locator('.piece-card.is-shown').wait_for()
 page.locator('.set-reference-thumbnails button').first.click()
 assert page.locator('.piece-card.is-shown').count()==0
 first=page.locator('.piece-card').first
 first.locator('.set-detail-cart').click()
 assert len(page.evaluate("JSON.parse(localStorage.getItem('kent-cart')).state.lines"))==1
 first.locator('.set-detail-cart').click()
 assert len(page.evaluate("JSON.parse(localStorage.getItem('kent-cart')).state.lines"))==0
 page.locator('.set-detail-info > .set-detail-actions > .set-detail-cart').click()
 cart=page.evaluate("JSON.parse(localStorage.getItem('kent-cart')).state.lines")
 assert cart[0]['slug']==slug
 page.locator('.set-detail-info > .set-detail-actions > .set-detail-cart').click()
 heading=page.locator('.set-accordions button').first
 assert heading.get_attribute('aria-expanded')=='false'
 heading.click()
 assert heading.get_attribute('aria-expanded')=='true'
 page.goto('http://localhost:5173/ar/products/trust-black-set',wait_until='domcontentloaded')
 page.locator('.set-detail-info .finish-tile').first.wait_for(timeout=60000)
 selected=page.locator('.set-detail-info .finish-tile:not(.is-selected)').first
 if selected.count():
  selected.click()
  page.wait_for_timeout(1500)
  page.wait_for_function("!document.querySelector('.set-detail-gallery [aria-busy=true]')")
  assert page.locator('.piece-card').count()>0
 page.evaluate("localStorage.setItem('kent-theme','light')")
 page.goto(f'http://localhost:5173/ar/products/{slug}',wait_until='domcontentloaded')
 page.locator('.piece-card').first.wait_for(timeout=60000)
 page.wait_for_function("[...document.querySelectorAll('.set-detail-gallery img')].every(i=>i.complete&&i.naturalWidth)",timeout=60000)
 page.screenshot(path=str(out/'set-layout-light.png'),full_page=True)
 print('interactions: thumbnails, piece cart, set cart, accordion, color switch passed')
 print('errors',errors)
 b.close()
