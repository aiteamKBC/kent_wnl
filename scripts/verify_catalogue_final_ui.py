import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
OUT=Path(__file__).resolve().parents[1]/'output/catalogue-full-review'
results=[]
with sync_playwright() as p:
 b=p.chromium.launch();page=b.new_page(viewport={'width':1400,'height':1000})
 for slug,count,price in [('joooz-set',13,26000),('trust-brown-set',11,10000)]:
  page.goto('http://localhost:5173/en/products/'+slug,wait_until='domcontentloaded')
  expect(page.locator('.set-contents-count')).to_contain_text(str(count)+' units',timeout=90000)
  expect(page.locator('.set-detail-price')).to_contain_text(f'{price:,}')
  results.append({'slug':slug,'visible_count':count,'visible_price':price})
 page.goto('http://localhost:5173/ar/products/joooz-letter-opener',wait_until='domcontentloaded')
 page.locator('img[src*="walnut-letter-opener"]').first.scroll_into_view_if_needed(timeout=60000)
 try:
  page.wait_for_function("Array.from(document.images).some(i=>i.complete&&i.naturalWidth>0&&(i.currentSrc||i.src).includes('walnut-letter-opener'))",timeout=90000)
 except Exception:
  (OUT/'piece-image-debug.json').write_text(json.dumps({'url':page.url,'body':page.locator('body').inner_text(),'images':page.locator('img').evaluate_all('(xs)=>xs.map(i=>({src:i.src,currentSrc:i.currentSrc,width:i.naturalWidth}))')},ensure_ascii=False,indent=2),'utf8')
  raise
 results.append({'walnut_source_image_loaded':True})
 b.close()
(OUT/'final-ui-verification.json').write_text(json.dumps(results,indent=2),'utf8')
print('Verified authoritative counts/prices in UI and restored PDF piece image.')
