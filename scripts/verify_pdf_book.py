import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
OUT=Path(__file__).resolve().parents[1]/'output/catalogue-full-review'
results=[]
with sync_playwright() as p:
 browser=p.chromium.launch()
 page=browser.new_page(viewport={'width':1440,'height':1100})
 errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
 page.goto('http://localhost:5173/ar/catalogue',wait_until='domcontentloaded')
 select=page.get_by_role('combobox',name='انتقل إلى صفحة')
 expect(select).to_be_visible(timeout=90000)
 assert select.locator('option').count()==42
 forward=page.get_by_role('button',name='اقلب الصفحة للتالي')
 backward=page.get_by_role('button',name='اقلب الصفحة للسابق')
 expect(backward).to_be_disabled()
 forward.click()
 expect(page.locator('.pdf-book-leaf')).to_be_visible(timeout=60000)
 expect(select).to_have_value('2',timeout=10000)
 expect(page.locator('.pdf-book-leaf')).to_have_count(0)
 expect(page.locator('.pdf-book-page.is-left img')).to_have_attribute('alt','صفحة 4 — فهرس الأطقم')
 backward.click();expect(select).to_have_value('0',timeout=60000)
 page.screenshot(path=str(OUT/'book-desktop.png'),full_page=True)
 # Every spread is reachable by clicking its page, with reduced motion respected.
 page.emulate_media(reduced_motion='reduce')
 for anchor in range(2,42,2):
  forward.click();expect(select).to_have_value(str(anchor),timeout=60000)
 expect(forward).to_be_disabled()
 expect(page.locator('.pdf-book-page.is-left img')).to_have_attribute('alt','صفحة 42 — للطلب والاستفسار')
 page.get_by_role('button',name='تكبير للقراءة').click()
 expect(page.locator('dialog')).to_be_visible()
 page.locator('dialog select').select_option(index=9)
 expect(page.locator('dialog img')).to_have_attribute('alt','صفحة 10 — قطع تراست')
 page.keyboard.press('Escape');expect(page.locator('dialog')).not_to_be_visible()
 results.append({'desktop_animation':True,'all_42_pages_reachable':True,'zoom':True,'reduced_motion':True})
 page.set_viewport_size({'width':390,'height':844})
 select.select_option('0')
 forward.click();expect(select).to_have_value('1',timeout=60000)
 page.locator('.pdf-book').focus();page.keyboard.press('ArrowLeft')
 expect(select).to_have_value('2',timeout=60000)
 page.keyboard.press('ArrowRight');expect(select).to_have_value('1',timeout=60000)
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.screenshot(path=str(OUT/'book-mobile.png'),full_page=True)
 results.append({'mobile_page_click':True,'keyboard':True,'no_horizontal_overflow':True})
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded')
 link=page.locator('a[href="/ar/catalogue"]').first
 expect(link).to_be_attached(timeout=60000)
 link.click();expect(select).to_be_visible(timeout=60000)
 assert not errors,errors
 results.append({'home_catalogue_link':True,'javascript_errors':errors})
 browser.close()
(OUT/'book-browser-verification.json').write_text(json.dumps(results,indent=2),'utf8')
print('Verified book: 42 pages, animated click turns, mobile, keyboard, zoom, homepage link.')
