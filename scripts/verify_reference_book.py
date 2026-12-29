"""Check the supplied revision, book frame, click turns, and mobile reading."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
OUT=Path(__file__).resolve().parents[1]/'output/book-reference'
manifest=json.loads((OUT/'book/manifest.json').read_text('utf8'))
prefix='pdf-'+manifest['source_sha256'][:12]
with sync_playwright() as p:
 browser=p.chromium.launch()
 page=browser.new_page(viewport={'width':1440,'height':1100})
 page.goto('http://localhost:5173/en/catalogue',wait_until='domcontentloaded')
 select=page.get_by_role('combobox',name='Go to page')
 expect(select).to_be_visible(timeout=60000)
 cookie=page.get_by_role('button',name='Necessary only',exact=True)
 if cookie.count():cookie.click()
 assert select.locator('option').count()==42
 for image in page.locator('.pdf-book-page img').all():
  expect(image).to_have_attribute('src',__import__('re').compile(prefix))
 expect(page.locator('.book-corner')).to_have_count(4)
 page.get_by_role('button',name='Turn page forward',exact=True).click()
 expect(page.locator('.pdf-book-leaf')).to_be_visible(timeout=60000)
 expect(select).to_have_value('2',timeout=10000)
 page.wait_for_function("Array.from(document.querySelectorAll('.pdf-book-page img')).every(i=>i.complete&&i.naturalWidth>0)")
 page.locator('.pdf-book-desk').screenshot(path=str(OUT/'book-spread-desktop.png'))
 page.get_by_role('button',name='Turn page backward',exact=True).click()
 expect(select).to_have_value('0',timeout=10000)
 select.select_option('5')
 page.wait_for_function("Array.from(document.querySelectorAll('.pdf-book-page img')).every(i=>i.complete&&i.naturalWidth>0)",timeout=60000)
 page.locator('.pdf-book-desk').screenshot(path=str(OUT/'book-product-spread.png'))
 page.get_by_role('button',name='Enlarge to read').click()
 expect(page.locator('dialog')).to_be_visible()
 page.keyboard.press('Escape')
 page.set_viewport_size({'width':390,'height':844})
 expect(page.locator('.pdf-book-desk')).to_have_class(__import__('re').compile('is-single'))
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 page.locator('.pdf-book-desk').screenshot(path=str(OUT/'book-mobile.png'))
 browser.close()
(OUT/'ui-verification.json').write_text(json.dumps({'source_sha256':manifest['source_sha256'],'pages':42,'animated_page_clicks':True,'gold_corners':4,'mobile_no_overflow':True,'zoom':True},indent=2),'utf8')
print('Verified latest PDF source, binding, page turns, enlarged reading and mobile layout.')
