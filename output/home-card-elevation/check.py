from playwright.sync_api import sync_playwright
from pathlib import Path
import json
out=Path('output/home-card-elevation')
with sync_playwright() as p:
 b=p.chromium.launch()
 page=b.new_page(viewport={'width':1440,'height':900},device_scale_factor=1)
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded',timeout=60000)
 page.locator('.kh-set').first.wait_for(timeout=60000)
 page.locator('.kh-categories a').first.wait_for(timeout=60000)
 page.locator('.kc-card').first.wait_for(timeout=60000)
 cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
 if cookie.count(): cookie.click()
 page.wait_for_timeout(1500)
 results=[]
 for theme in ['light','dark']:
  page.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
  page.wait_for_timeout(300)
  for width in [1440,768,390,360]:
   page.set_viewport_size({'width':width,'height':900})
   page.wait_for_timeout(200)
   for selector in ['#home-sets','.kh-category-editorial','#home-pieces','#home-crystal']:
    page.locator(selector).scroll_into_view_if_needed()
    page.wait_for_timeout(250)
   overflow=page.evaluate('document.documentElement.scrollWidth>innerWidth')
   assert not overflow,(theme,width)
   results.append({'theme':theme,'width':width,'overflow':overflow})
   if width in [1440,390]:
    for name,selector in [('sets','#home-sets'),('categories','.kh-category-editorial'),('pieces','#home-pieces')]:
     page.locator(selector).screenshot(path=str(out/f'{theme}-{width}-{name}.png'))
  page.set_viewport_size({'width':1440,'height':900})
  page.screenshot(path=str(out/f'{theme}-full.png'),full_page=True)
 # CSS on/off comparison: hero and video computed styles and product content remain identical.
 def protected():
  return page.evaluate('''()=>({hero:[...document.querySelectorAll('.kh-hero,.kh-hero *,.kh-promo-video-wrap,.kh-promo-video-wrap *')].map(e=>{let s=getComputedStyle(e);return [e.tagName,s.width,s.height,s.color,s.background,s.objectFit,e.getAttribute('src')]}),content:[...document.querySelectorAll('.kh-set,.kh-piece,.kc-card')].map(e=>e.textContent),links:[...document.querySelectorAll('.kent-home a')].map(e=>e.getAttribute('href'))})''')
 enabled=protected()
 page.evaluate("()=>{document.querySelector('style[data-vite-dev-id$=\"home-card-elevation.css\"]').sheet.disabled=true}")
 disabled=protected()
 assert enabled==disabled,'Protected content/style changed'
 page.evaluate("()=>{document.querySelector('style[data-vite-dev-id$=\"home-card-elevation.css\"]').sheet.disabled=false}")
 swatch=page.locator('.kh-swatch').first
 if swatch.count():
  swatch.click(); assert swatch.get_attribute('aria-pressed')=='true'
 link=page.locator('.kh-set-actions a').first
 href=link.get_attribute('href');link.click();page.wait_for_url('**'+href,timeout=30000)
 (out/'checks.json').write_text(json.dumps({'viewports':results,'protectedHeroVideosContentLinks':'unchanged','swatch':'passed','detailsNavigation':'passed'},indent=2))
 print('PASS viewports, protected hero/videos/content/links, swatch and details navigation')
 b.close()

