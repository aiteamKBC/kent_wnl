from playwright.sync_api import sync_playwright
from pathlib import Path
out=Path('output/nameplate-product-review')
with sync_playwright() as p:
 b=p.chromium.launch();page=b.new_page(viewport={'width':390,'height':844})
 page.goto('http://localhost:5173/ar/products/joooz-set',wait_until='domcontentloaded',timeout=60000)
 page.locator('a.set-detail-personalize').wait_for(timeout=60000)
 page.locator('a.set-detail-personalize').click()
 page.wait_for_url('**/personalization?**',timeout=30000)
 assert 'product=joooz-set' in page.url
 canvas=page.locator('.signature-preview canvas');canvas.wait_for(timeout=60000)
 page.locator('[name=engravingName]').fill('أحمد محمد')
 page.locator('[name=engravingTitle]').fill('المدير التنفيذي')
 hashes=[]
 for color in ['gold','silver','black']:
  page.locator('.signature-engraving-options input[value='+color+']').check()
  page.wait_for_timeout(250)
  hashes.append(canvas.evaluate('(e)=>e.toDataURL()'))
 assert len(set(hashes))==3,'Engraving color preview did not change'
 for color in ['ذهبي','فضي']:
  page.locator('fieldset').filter(has=page.locator('legend',has_text='لون اللوحة')).get_by_role('button',name=color,exact=True).click()
  page.wait_for_timeout(250)
  assert canvas.evaluate('(e)=>e.toDataURL()')!=hashes[-1]
 assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
 page.locator('.signature-preview').screenshot(path=str(out/'mobile.png'))
 print('PASS set-to-personalization navigation, three engraving colors, gold/silver plate, mobile layout')
 b.close()
