from pathlib import Path
from playwright.sync_api import sync_playwright
import json
out=Path('output/premium-home-preview')
with sync_playwright() as p:
 b=p.chromium.launch()
 page=b.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded',timeout=60000)
 page.wait_for_timeout(8000)
 page.locator('.kh-hero:not(.is-introducing)').wait_for(timeout=90000)
 skip=page.get_by_role('button',name='تخطّي',exact=True)
 if skip.count(): skip.click()
 cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
 if cookie.count(): cookie.click()
 for y in range(0,10000,750):
  page.evaluate('(y)=>window.scrollTo(0,y)',y);page.wait_for_timeout(250)
 page.wait_for_timeout(1200)
 page.evaluate('window.scrollTo(0,0)')
 page.screenshot(path=str(out/'baseline-light.png'),full_page=True)
 hero_before=page.locator('.kh-hero').evaluate('(e)=>({html:e.outerHTML,css:getComputedStyle(e).cssText,height:e.getBoundingClientRect().height})')
 page.add_style_tag(path=str(out/'proposal.css'))
 results={}
 for theme in ['light','dark']:
  page.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
  page.wait_for_timeout(700)
  for y in range(0,10000,850):
   page.evaluate('(y)=>window.scrollTo(0,y)',y);page.wait_for_timeout(120)
  page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(400)
  page.screenshot(path=str(out/(theme+'-desktop.png')),full_page=True)
  page.locator('#home-sets').screenshot(path=str(out/(theme+'-sets.png')))
  results[theme]={'overflow':page.evaluate('document.documentElement.scrollWidth>innerWidth'),'cards':page.locator('.kh-set').count()}
  page.set_viewport_size({'width':390,'height':844})
  page.wait_for_timeout(300)
  page.screenshot(path=str(out/(theme+'-mobile.png')),full_page=True)
  results[theme]['mobileOverflow']=page.evaluate('document.documentElement.scrollWidth>innerWidth')
  page.set_viewport_size({'width':1440,'height':1000})
 results['heroHeightPreserved']=hero_before['height']==page.locator('.kh-hero').evaluate('(e)=>e.getBoundingClientRect().height')
 (out/'review.json').write_text(json.dumps(results,indent=2))
 print(json.dumps(results))
 b.close()

