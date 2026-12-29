from pathlib import Path
from playwright.sync_api import sync_playwright
OUT=Path(__file__).resolve().parents[1]/'output/catalogue-full-review'
with sync_playwright() as p:
 b=p.chromium.launch();page=b.new_page()
 page.route('**/renditions/products/catalogue-source/walnut-letter-opener-page07-v2/**',lambda route:route.fulfill(status=200,body='',content_type='image/webp'))
 page.goto('http://localhost:5173/ar/products/joooz-letter-opener',wait_until='domcontentloaded')
 page.wait_for_function("Array.from(document.images).some(i=>i.src.endsWith('walnut-letter-opener-page07-v2.png')&&i.complete&&i.naturalWidth>0)",timeout=60000)
 b.close()
(OUT/'image-fallback-verified.txt').write_text('An empty rendition correctly falls back to the original uploaded PDF image.','utf8')
print('Verified recovery from an empty image rendition using the source image.')
