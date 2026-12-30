from playwright.sync_api import sync_playwright
from pathlib import Path
import json
out=Path('output/dark-cream-cards')
with sync_playwright() as p:
 b=p.chromium.launch()
 page=b.new_page(viewport={'width':1440,'height':1000})
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded',timeout=60000)
 for selector in ['.kh-categories a','.kh-set-actions a','.kh-piece','.kc-card']:
  page.locator(selector).first.wait_for(timeout=60000)
 cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
 if cookie.count():cookie.click()
 page.evaluate("document.documentElement.dataset.theme='dark'")
 for width in [1440,390]:
  page.set_viewport_size({'width':width,'height':1000})
  for name,selector in [('categories','.kh-category-editorial'),('sets','#home-sets'),('pieces','#home-pieces'),('crystal','#home-crystal')]:
   el=page.locator(selector);el.scroll_into_view_if_needed();page.wait_for_timeout(400)
   el.locator('img').evaluate_all('(imgs)=>Promise.all(imgs.map(i=>i.decode().catch(()=>{})))')
   page.wait_for_timeout(300)
   el.screenshot(path=str(out/f'dark-{width}-{name}.png'))
  assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
 # The old media colour must not affect any layout, text or destination.
 def state():
  return page.locator('#home-sets').evaluate('''e=>({text:e.textContent,boxes:[...e.querySelectorAll('section,img,a,button')].map(x=>{let r=x.getBoundingClientRect();return [r.x,r.y,r.width,r.height,x.getAttribute('href'),x.getAttribute('src')]})})''')
 before=state()
 style=page.add_style_tag(content="html[data-theme='dark'] #main .kent-home {--home-card-studio:radial-gradient(ellipse at 50% 42%, #956044, #583522 58%, #291810)}")
 assert state()==before
 style.evaluate('(e)=>e.remove()')
 (out/'checks.json').write_text(json.dumps({'layoutTextLinksImages':'unchanged','desktopMobileOverflow':False,'change':'dark cream card palette'},indent=2))
 print('PASS: dark card palette reviewed; layout, text, links and image sources unchanged')
 b.close()



