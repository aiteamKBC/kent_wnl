import sys,os
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1280,'height':1000})
 page.goto('http://localhost:5173/ar')
 section=page.locator('#home-pieces')
 section.wait_for(timeout=60000)
 cards=section.locator('.catalog-reference-card')
 cards.first.wait_for(timeout=60000)
 links=cards.locator('.catalog-info-link').evaluate_all('(els)=>els.map(e=>e.getAttribute("href").split("?")[0].split("/").pop())')
 assert set(links)=={'marron-serving-box','handmade-gold-nameplate','handmade-brown-nameplate'},links
 cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
 if cookie.count():cookie.click()
 section.scroll_into_view_if_needed()
 page.wait_for_function("[...document.querySelectorAll('#home-pieces img')].every(i=>i.complete&&i.naturalWidth)")
 section.screenshot(path='output/catalogue-lag-fix/home-standalone-pieces.png')
 for slug in links:
  page.goto('http://localhost:5173/ar/products/'+slug)
  page.locator('h1').first.wait_for(timeout=60000)
  assert page.locator('h1').first.inner_text().strip()
 print('Three standalone pieces visible, images loaded and all three detail pages opened:',links)
 b.close()
