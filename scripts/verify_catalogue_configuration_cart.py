import json
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT=Path(__file__).resolve().parents[1]/'output/latest-catalogue-audit'
results=[]
with sync_playwright() as p:
 browser=p.chromium.launch()
 page=browser.new_page(viewport={'width':1440,'height':1000})
 page.goto('http://localhost:5173/en/products/leyenda-brown-set',wait_until='domcontentloaded')
 page.get_by_role('group',name='Set configuration').wait_for(timeout=60000)
 for label,slug,price,count in [('With crystal stand','leyenda-brown-crystal-set',17000,14),('With nameplate','leyenda-brown-oval-set',16500,14),('With pen holder','leyenda-brown-set',15500,13)]:
  button=page.get_by_role('group',name='Set configuration').get_by_role('button',name=re.compile(label))
  button.click()
  page.wait_for_function("slug => document.querySelector('a[href*=\"personalization?\"]')?.getAttribute('href')?.includes(slug)",arg=slug)
  assert button.get_attribute('aria-pressed')=='true'
  assert f'{price:,}' in page.locator('.set-detail-price').inner_text()
  assert f'{count} units' in page.locator('.set-contents-count').inner_text()
  page.locator('.set-detail-actions > .set-detail-cart').click()
  lines=page.evaluate("JSON.parse(localStorage.getItem('kent-cart')).state.lines")
  line=next(x for x in lines if x['slug']==slug)
  assert line['unitPrice']==price and line['qty']==1
  results.append({'slug':slug,'price':price,'count':count,'cart_verified':True})
 assert len(lines)==3
 page.goto('http://localhost:5173/en/products/lilac-brown-set',wait_until='domcontentloaded')
 page.get_by_role('group',name='Set configuration').wait_for(timeout=60000)
 for label,slug,price in [('With clock','lilac-brown-clock-set',12500),('Without clock','lilac-brown-set',12000)]:
  button=page.get_by_role('group',name='Set configuration').get_by_role('button',name=re.compile('^'+label))
  button.click()
  page.wait_for_function("slug => document.querySelector('a[href*=\"personalization?\"]')?.getAttribute('href')?.includes(slug)",arg=slug)
  assert f'{price:,}' in page.locator('.set-detail-price').inner_text()
  page.locator('.set-detail-actions > .set-detail-cart').click()
  lines=page.evaluate("JSON.parse(localStorage.getItem('kent-cart')).state.lines")
  assert next(x for x in lines if x['slug']==slug)['unitPrice']==price
  results.append({'slug':slug,'price':price,'cart_verified':True})
 page.screenshot(path=str(OUT/'configuration-cart-desktop.png'))
 page.set_viewport_size({'width':390,'height':844})
 page.goto('http://localhost:5173/ar/products/linora-set',wait_until='domcontentloaded')
 page.locator('.set-detail-lead').wait_for(timeout=60000)
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 assert 'كستنائي' in page.locator('.set-detail-lead').inner_text()
 assert 'قطعة قماش' not in page.locator('.set-accordions').inner_text()
 page.screenshot(path=str(OUT/'linora-mobile.png'),full_page=True)
 browser.close()
(OUT/'configuration-cart-verification.json').write_text(json.dumps(results,indent=2),'utf8')
print('Three configuration selections preserve their own prices and quantities in cart; Linora mobile checked.')
