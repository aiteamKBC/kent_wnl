import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
OUT=Path(__file__).resolve().parents[1]/'output/clean-product-photos'
results=[]
with sync_playwright() as p:
 b=p.chromium.launch();page=b.new_page(viewport={'width':1400,'height':1000})
 for slug in ['trust-brown-set','joooz-set']:
  page.goto('http://localhost:5173/ar/products/'+slug,wait_until='domcontentloaded')
  expect(page.locator('.piece-card-media').first).to_be_visible(timeout=60000)
  for card in page.locator('.piece-card-media').all(): card.scroll_into_view_if_needed()
  page.wait_for_function("Array.from(document.querySelectorAll('.piece-card-media img')).every(i=>i.complete&&i.naturalWidth>0)",timeout=60000)
  data=page.locator('.piece-card-media').evaluate_all("xs=>xs.map(e=>({background:getComputedStyle(e).backgroundImage,filter:getComputedStyle(e.querySelector('img')).filter,src:e.querySelector('img').currentSrc}))")
  assert all(x['background']=='none' and x['filter']=='none' for x in data),data
  assert page.locator('img[data-studio-dimensions=true]').count()==0
  page.locator('.piece-card-media').first.scroll_into_view_if_needed()
  page.screenshot(path=str(OUT/(slug+'-desktop.png')))
  page.locator('.piece-card-media.is-button').first.click()
  expect(page.locator('.piece-card-media.is-button').first).to_have_attribute('aria-pressed','true')
  page.screenshot(path=str(OUT/(slug+'-zoom.png')))
  results.append({'slug':slug,'cards':len(data),'filters_removed':True,'zoom_opened':True})
 page.set_viewport_size({'width':390,'height':844})
 page.goto('http://localhost:5173/ar/products/trust-brown-set',wait_until='domcontentloaded')
 expect(page.locator('.piece-card-media').first).to_be_visible(timeout=60000)
 page.locator('.piece-card-media').first.scroll_into_view_if_needed()
 page.screenshot(path=str(OUT/'trust-mobile.png'))
 b.close()
(OUT/'ui-verification.json').write_text(json.dumps(results,indent=2),'utf8')
print(results)
