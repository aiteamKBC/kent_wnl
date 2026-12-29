from playwright.sync_api import sync_playwright
from pathlib import Path
import json
out=Path('output/home-image-sizing')
with sync_playwright() as p:
 b=p.chromium.launch()
 page=b.new_page(viewport={'width':1440,'height':900})
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded',timeout=60000)
 for selector in ['.kh-set-actions a','.kh-categories a','.kh-piece']:
  page.locator(selector).first.wait_for(timeout=60000)
 cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
 if cookie.count():cookie.click()
 results=[]
 for theme in ['light','dark']:
  page.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
  for width in [1440,390]:
   page.set_viewport_size({'width':width,'height':900})
   for name,selector in [('sets','#home-sets'),('categories','.kh-category-editorial'),('pieces','#home-pieces')]:
    el=page.locator(selector);el.scroll_into_view_if_needed();page.wait_for_timeout(350)
    data=el.locator('img').evaluate_all('''es=>es.map(e=>{let s=getComputedStyle(e);return {loaded:e.complete&&e.naturalWidth>0,fit:s.objectFit,padding:parseFloat(s.paddingLeft),width:e.getBoundingClientRect().width}})''')
    assert all(x['fit']=='contain' and x['padding']>0 for x in data),data
    el.screenshot(path=str(out/f'{theme}-{width}-{name}.png'))
    results.append({'theme':theme,'width':width,'section':name,'images':data})
   assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
 # Compare current framing with the former 7% padding: layout must not move.
 def geometry():
  return page.locator('.kh-set,.kh-piece,.kh-categories a,.kh-section-cta,.kh-set-actions').evaluate_all('(es)=>es.map(e=>{let r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})')
 current=geometry()
 old=page.add_style_tag(content='html:root:root #root #main .kent-home :is(.kh-set-media > img,.kh-piece-media > img,.kh-categories img){padding:7%}')
 assert geometry()==current,'Card layout changed'
 old.evaluate('(e)=>e.remove()')
 (out/'checks.json').write_text(json.dumps({'images':results,'cardAndActionGeometry':'unchanged','overflow':False},indent=2))
 print('PASS: contained image sizing, unchanged card/action geometry, desktop/mobile in both themes')
 b.close()
