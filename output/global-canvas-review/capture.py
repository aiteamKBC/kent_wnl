"""Reuse the read-only QA context; wait for actual page content before capture."""
from pathlib import Path
source=Path('output/global-canvas-review/check.py').read_text('utf8')
prefix=source.split("  page.goto('http://localhost:5173/ar'")[0]
body='''  cases=[('products','.catalog-product-card'),('products/velora-set','.set-detail'),('cart','.cart-page'),('about','main h1')]
  for path,selector in cases:
   page.goto('http://localhost:5173/ar/'+path,wait_until='domcontentloaded')
   page.wait_for_selector(selector,timeout=60000)
   page.evaluate('document.fonts.ready')
   page.wait_for_timeout(500)
   page.screenshot(path=str(OUT/f'{path.replace("/","-")}-{theme}.png'),full_page=True)
   print(path,theme,'content loaded and captured',flush=True)
  ctx.close()
 browser.close()
'''
exec(compile(prefix+body,'capture-context','exec'))
