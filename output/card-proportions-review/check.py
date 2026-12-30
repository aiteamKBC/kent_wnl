from playwright.sync_api import sync_playwright
from pathlib import Path
import json
out=Path('output/card-proportions-review')
with sync_playwright() as p:
 b=p.chromium.launch()
 page=b.new_page(viewport={'width':1440,'height':900})
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded',timeout=60000)
 for selector in ['.kh-set-actions a','.kh-categories a','.kh-piece']:
  page.locator(selector).first.wait_for(timeout=60000)
 cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
 if cookie.count():cookie.click()
 report=[]
 for theme in ['light','dark']:
  page.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
  for width in [1440,1024,768,390,360]:
   page.set_viewport_size({'width':width,'height':900})
   for name,selector in [('sets','#home-sets'),('categories','.kh-category-editorial'),('pieces','#home-pieces')]:
    section=page.locator(selector);section.scroll_into_view_if_needed()
    section.locator('img').evaluate_all('(imgs)=>Promise.all(imgs.map(i=>i.decode().catch(()=>{})))')
    page.wait_for_timeout(150)
    images=section.locator('img').evaluate_all('''es=>es.map(e=>{const s=getComputedStyle(e),r=e.getBoundingClientRect(),card=e.closest('.kh-set,.kh-piece,.kh-categories a').getBoundingClientRect();return {loaded:e.complete&&e.naturalWidth>0,fit:s.objectFit,transform:s.transform,padding:parseFloat(s.paddingLeft),inside:r.left>=card.left-1&&r.right<=card.right+1&&r.top>=card.top-1&&r.bottom<=card.bottom+1,usableWidth:r.width-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight),usableHeight:r.height-parseFloat(s.paddingTop)-parseFloat(s.paddingBottom)}})''')
    assert all(x['loaded'] and x['fit']=='contain' and x['inside'] and x['usableWidth']>0 and x['usableHeight']>0 and x['transform'] in ['none','matrix(1, 0, 0, 1, 0, 0)'] for x in images),(theme,width,name,images)
    overflow=section.locator('.kh-set,.kh-piece,.kh-categories a').evaluate_all('(es)=>es.some(e=>e.scrollWidth>e.clientWidth+1)')
    assert not overflow,(theme,width,name,'card overflow')
    report.append({'theme':theme,'width':width,'section':name,'images':images})
    if width in [1440,390]:section.screenshot(path=str(out/f'{theme}-{width}-{name}.png'))
   assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
 (out/'checks.json').write_text(json.dumps(report,indent=2))
 print('PASS: 30 section/viewport checks; all product images loaded, contained, unzoomed, inside cards; no overflow')
 b.close()

