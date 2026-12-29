from pathlib import Path
from playwright.sync_api import sync_playwright,expect
OUT=Path(__file__).resolve().parents[1]/'output/clean-product-photos'
with sync_playwright() as p:
 b=p.chromium.launch();page=b.new_page(viewport={'width':1400,'height':1000})
 page.goto('http://localhost:5173/ar/products/joooz-set',wait_until='domcontentloaded')
 photo=page.locator('img[src*="brown-walnut-set-studio-v1"]').first
 expect(photo).to_be_visible(timeout=60000)
 page.wait_for_function("Array.from(document.images).some(i=>i.src.includes('brown-walnut-set-studio-v1')&&i.complete&&i.naturalWidth>0)")
 page.screenshot(path=str(OUT/'walnut-transparent-detail.png'))
 page.goto('http://localhost:5173/en/sets',wait_until='domcontentloaded')
 expect(page.locator('article.kset-card')).to_have_count(6,timeout=60000)
 page.screenshot(path=str(OUT/'transparent-set-cards-1.png'),full_page=True)
 page.get_by_role('button',name='Next',exact=True).click()
 expect(page.locator('article.kset-card')).to_have_count(2,timeout=60000)
 page.screenshot(path=str(OUT/'transparent-set-cards-2.png'),full_page=True)
 b.close()
print('Verified transparent walnut photograph in detail and captured all eight set cards.')
