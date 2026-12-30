from playwright.sync_api import sync_playwright
from pathlib import Path
import json
out=Path('output/home-centered-actions')
with sync_playwright() as p:
 b=p.chromium.launch()
 page=b.new_page(viewport={'width':1440,'height':900})
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded',timeout=60000)
 page.locator('.kh-set-actions a').first.wait_for(timeout=60000)
 page.locator('.kh-categories a').first.wait_for(timeout=60000)
 page.locator('.kc-card').first.wait_for(timeout=60000)
 cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
 if cookie.count():cookie.click()
 checks=[]
 for theme in ['light','dark']:
  page.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
  for width in [1440,390]:
   page.set_viewport_size({'width':width,'height':900})
   for section in ['#home-sets','#home-pieces','#home-crystal']:
    el=page.locator(section);el.scroll_into_view_if_needed();page.wait_for_timeout(300)
    result=el.evaluate('''e=>{let h=e.querySelector('.kh-heading'),g=e.querySelector('.kh-grid,.kh-crystal-grid'),a=e.querySelector('.kh-section-cta a');let r=e.getBoundingClientRect(),gr=g.getBoundingClientRect(),ar=a.getBoundingClientRect();return {centered:Math.abs((ar.left+ar.right-r.left-r.right)/2)<2,below:ar.top>=gr.bottom,headingCentered:getComputedStyle(h).textAlign==='center',href:a.getAttribute('href')}}''')
    assert result['centered'] and result['below'] and result['headingCentered'],result
    checks.append({'theme':theme,'width':width,'section':section,**result})
    if section=='#home-pieces': el.screenshot(path=str(out/f'{theme}-{width}.png'))
   assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
 (out/'checks.json').write_text(json.dumps(checks,indent=2))
 print('PASS: headings centered, view-all links centered below grids, no overflow; both themes at desktop/mobile')
 b.close()
