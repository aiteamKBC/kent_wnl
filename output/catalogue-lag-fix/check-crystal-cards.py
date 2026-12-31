import sys,os
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1440,'height':1000})
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 data=page.request.get('http://localhost:5173/api/crystal/?lang=ar').json()
 page.goto('http://localhost:5173/ar')
 cards=page.locator('#home-crystal .kc-reference-card')
 cards.first.wait_for(timeout=60000)
 assert cards.count()==sum(bool(x.get('featured')) for x in data)
 cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
 if cookie.count():cookie.click()
 page.locator('#home-crystal').scroll_into_view_if_needed()
 page.wait_for_function("[...document.querySelectorAll('#home-crystal img')].every(i=>i.complete&&i.naturalWidth)")
 page.locator('#home-crystal').screenshot(path='output/catalogue-lag-fix/crystal-card-home.png')
 def media():
  return page.locator('.kc-reference-card .kc-card-media').evaluate_all('(els)=>els.map(e=>({bg:getComputedStyle(e).backgroundImage,color:getComputedStyle(e).backgroundColor,src:e.querySelector("img").src,padding:getComputedStyle(e.querySelector("img")).padding,fit:getComputedStyle(e.querySelector("img")).objectFit}))')
 before=media()
 page.evaluate("[...document.styleSheets].forEach(s=>{if(s.ownerNode?.getAttribute('data-vite-dev-id')?.includes('crystal-card-reference.css'))s.disabled=true})")
 assert before==media()
 page.evaluate("[...document.styleSheets].forEach(s=>s.disabled=false)")
 page.locator('#home-crystal .kh-section-cta a').click()
 page.wait_for_url('**/ar/crystal')
 page.locator('.kc-reference-card').first.wait_for(timeout=60000)
 seen=[]
 while True:
  seen+=page.locator('.kc-reference-card').evaluate_all('(els)=>els.map(e=>e.getAttribute("href").split("/").pop())')
  nxt=page.locator('.kc-pagination button').last
  if nxt.is_disabled():break
  nxt.click()
  page.wait_for_timeout(200)
 assert set(seen)=={x['slug'] for x in data},(seen,len(data))
 page.locator('.kc-filter').nth(2).click()
 page.wait_for_timeout(300)
 assert page.locator('.kc-reference-card').count()==min(6,sum(x['color']=='silver' for x in data))
 page.locator('.kc-filter').first.click()
 page.set_viewport_size({'width':390,'height':900})
 assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
 page.screenshot(path='output/catalogue-lag-fix/crystal-card-mobile.png',full_page=True)
 href=page.locator('.kc-reference-card').first.get_attribute('href')
 page.locator('.kc-reference-card').first.click()
 page.wait_for_url('**'+href)
 assert not errors,errors
 print('Home featured cards, view all, all',len(data),'crystals across pagination, silver filter, mobile width, detail link and unchanged photo backgrounds passed',flush=True)
 b.close()
