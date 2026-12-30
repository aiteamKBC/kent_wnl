from playwright.sync_api import sync_playwright
from pathlib import Path
import json
out=Path('output/light-wood-grain')
with sync_playwright() as p:
 b=p.chromium.launch()
 page=b.new_page(viewport={'width':1440,'height':1000})
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded',timeout=60000)
 for selector in ['.kh-categories a','.kh-set-actions a','.kh-piece']:
  page.locator(selector).first.wait_for(timeout=60000)
 cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
 if cookie.count():cookie.click()
 style="style[data-vite-dev-id$='light-wood-grain.css']"
 def protected():
  return page.locator('.kh-set,.kh-piece,.kh-categories a,.kh-hero,.kh-promo-video-wrap,.kh-section-cta').evaluate_all('''es=>es.map(e=>{let s=getComputedStyle(e),r=e.getBoundingClientRect();return [e.className,r.width,r.height,s.backgroundImage,s.backgroundColor,s.color,s.padding,s.borderRadius]})''')
 results={}
 for theme in ['light','dark']:
  page.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
  page.wait_for_timeout(500)
  before=protected()
  canvas=page.locator('#main').evaluate('(e)=>getComputedStyle(e).backgroundImage')
  page.locator(style).evaluate('(e)=>e.sheet.disabled=true')
  page.wait_for_timeout(300)
  assert protected()==before,'Protected component style changed'
  if theme=='dark':assert canvas==page.locator('#main').evaluate('(e)=>getComputedStyle(e).backgroundImage')
  page.locator(style).evaluate('(e)=>e.sheet.disabled=false')
  results[theme]='protected components unchanged'
 page.evaluate("document.documentElement.dataset.theme='light'")
 bg=page.locator('#main').evaluate('(e)=>getComputedStyle(e).backgroundImage')
 url=bg.split('url("')[1].split('")')[0]
 response=page.request.get(url);assert response.ok and 'image' in response.headers.get('content-type','')
 results['texture']='loaded successfully'
 for width in [1440,390]:
  page.set_viewport_size({'width':width,'height':1000})
  for name,selector in [('sets','#home-sets'),('categories','.kh-category-editorial')]:
   el=page.locator(selector);el.scroll_into_view_if_needed()
   el.locator('img').evaluate_all('(imgs)=>Promise.all(imgs.map(i=>i.decode().catch(()=>{})))')
   page.wait_for_timeout(400)
   el.screenshot(path=str(out/f'light-{width}-{name}.png'))
  assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
 results['overflow']=False
 (out/'checks.json').write_text(json.dumps(results,indent=2))
 print(json.dumps(results))
 b.close()
