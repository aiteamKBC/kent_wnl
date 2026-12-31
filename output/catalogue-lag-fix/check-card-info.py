import sys,os
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1280,'height':1000})
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 for route in ['','sets','products']:
  page.goto('http://localhost:5173/ar/'+route)
  page.locator('.catalog-info').first.wait_for(timeout=60000)
  cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
  if cookie.count():cookie.click()
  page.wait_for_timeout(700)
  assert page.locator('.catalog-info .k-price').count()==page.locator('.catalog-info').count()
  assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
  page.screenshot(path='output/catalogue-lag-fix/cards-'+(route or 'home')+'.png',full_page=True)
  cards=page.locator('.catalog-reference-card')
  for i in range(cards.count()):
   buttons=cards.nth(i).locator('.catalog-info button')
   if buttons.count()>1:
    buttons.nth(1).click()
    page.wait_for_timeout(1300)
    assert cards.nth(i).locator('.catalog-info-link').get_attribute('href').startswith('/ar/products/')
    break
  page.set_viewport_size({'width':390,'height':900})
  assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
  page.screenshot(path='output/catalogue-lag-fix/cards-'+(route or 'home')+'-mobile.png',full_page=True)
  page.set_viewport_size({'width':1280,'height':1000})
  print('verified cards',route or 'home',cards.count(),flush=True)
 print('errors',errors,flush=True)
 assert not errors
 b.close()
