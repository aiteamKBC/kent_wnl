import json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT=Path(__file__).resolve().parent
results=[]
with sync_playwright() as p:
 browser=p.chromium.launch()
 page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
 errors=[]
 page.on('pageerror',lambda error: errors.append(str(error)))
 page.goto('http://localhost:5173/en/products/leyenda-brown-set',wait_until='networkidle')
 page.get_by_role('button',name=re.compile('With pen holder')).wait_for()
 for label,price,slug in [('With crystal stand','16,500','leyenda-brown-crystal-set'),('With nameplate','16,000','leyenda-brown-oval-set'),('With pen holder','14,500','leyenda-brown-set')]:
  page.get_by_role('button',name=re.compile(label)).click()
  page.wait_for_function("slug => document.querySelector('a[href*=\"personalization?\"]')?.getAttribute('href')?.includes(slug)",arg=slug)
  assert page.get_by_role('button',name=re.compile(label)).get_attribute('aria-pressed')=='true'
  assert price in page.locator('.set-detail-info').inner_text()
  results.append({'configuration':label,'slug':slug,'price':price,'passed':True})
 page.screenshot(path=str(OUT/'leyenda-configurations-desktop.png'),full_page=False)
 page.goto('http://localhost:5173/en/products/lilac-set',wait_until='networkidle')
 page.get_by_role('button',name=re.compile('With clock')).click()
 page.wait_for_function("() => document.querySelector('a[href*=\"personalization?\"]')?.getAttribute('href')?.includes('lilac-clock-set')")
 assert '12,000' in page.locator('.set-detail-info').inner_text()
 results.append({'configuration':'Lilac black with clock','passed':True})
 page.set_viewport_size({'width':390,'height':844})
 page.goto('http://localhost:5173/ar/products/leyenda-brown-set',wait_until='networkidle')
 page.locator('.set-detail-info button[aria-pressed]').first.wait_for()
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.screenshot(path=str(OUT/'leyenda-configurations-mobile.png'),full_page=True)
 page.evaluate("localStorage.setItem('kent-theme','light')")
 page.reload(wait_until='networkidle')
 page.locator('.set-detail-info button[aria-pressed]').first.wait_for()
 page.screenshot(path=str(OUT/'leyenda-configurations-light-mobile.png'),full_page=True)
 page.set_viewport_size({'width':1440,'height':1000})
 page.goto('http://localhost:5173/ar/crystal',wait_until='networkidle')
 page.screenshot(path=str(OUT/'crystal-prices-light.png'),full_page=True)
 crystal=page.request.get('http://localhost:5173/api/crystal/?lang=en').json()
 expected={'gold-crystal-watch':1500,'gold-watch-cards-thin-pen':2400,'silver-watch-black-base-2pens':2400,'gold-watch-cards-pen':1800,'gold-watch-black-pen':2000}
 for item in crystal:
  if item['slug'] in expected:assert float(item['price'])==expected[item['slug']]
 results.append({'crystal_prices':len(expected),'passed':True})
 assert not errors,errors
 (OUT/'browser-verification.json').write_text(json.dumps({'checks':results,'errors':errors},indent=2),'utf8')
 browser.close()
print('Browser configuration checks passed')

