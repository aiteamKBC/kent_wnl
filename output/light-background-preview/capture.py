from playwright.sync_api import sync_playwright
from pathlib import Path
out=Path('output/light-background-preview')
import base64
texture='data:image/jpeg;base64,'+base64.b64encode(Path('frontend/src/assets/textures/wood-light.jpg').read_bytes()).decode()
css=(out/'proposal.css').read_text(encoding='utf-8-sig').replace('/src/assets/textures/wood-light.jpg',texture)
with sync_playwright() as p:
 b=p.chromium.launch()
 page=b.new_page(viewport={'width':1440,'height':1000})
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded',timeout=60000)
 page.evaluate("document.documentElement.dataset.theme='light'")
 for selector in ['.kh-categories a','.kh-set-actions a','.kh-piece']:
  page.locator(selector).first.wait_for(timeout=60000)
 cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
 if cookie.count():cookie.click()
 page.add_style_tag(content=css)
 for name,selector in [('sets','#home-sets'),('categories','.kh-category-editorial')]:
  el=page.locator(selector);el.scroll_into_view_if_needed()
  el.locator('img').evaluate_all('(imgs)=>Promise.all(imgs.map(i=>i.decode().catch(()=>{})))')
  page.wait_for_timeout(500)
  el.screenshot(path=str(out/(name+'.png')))
 for y in range(0,10000,750):
  page.evaluate('(y)=>window.scrollTo(0,y)',y);page.wait_for_timeout(150)
 page.locator('.kent-home img').evaluate_all('(imgs)=>Promise.all(imgs.map(i=>i.decode().catch(()=>{})))')
 page.screenshot(path=str(out/'full-page.png'),full_page=True)
 page.set_viewport_size({'width':390,'height':844})
 page.locator('.kh-category-editorial').screenshot(path=str(out/'mobile.png'))
 # Standalone swatch of exactly the same CSS background for review.
 swatch=b.new_page(viewport={'width':1440,'height':1000})
 swatch.goto('http://localhost:5173/',wait_until='domcontentloaded')
 swatch.set_content('<html data-theme="light"><body style="margin:0"><div class="kent-store-canvas" style="width:100vw;height:100vh"></div></body></html>')
 
 swatch.add_style_tag(content=css)
 swatch.wait_for_timeout(1000)
 swatch.screenshot(path=str(out/'background-only.png'))
 print('Preview screenshots saved. Application files unchanged.')
 b.close()

