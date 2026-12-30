from playwright.sync_api import sync_playwright
import json
from pathlib import Path
out=Path('output/nameplate-product-review')
with sync_playwright() as p:
 request=p.request.new_context(base_url='http://localhost:5173')
 payload=request.get('/api/products/?type=full-sets&page_size=100&lang=en',timeout=60000).json()
 print('count',payload.get('count'),flush=True)
 rows=[]
 for item in payload.get('results',[]):
  product=request.get('/api/products/'+item['slug']+'/?lang=en',timeout=60000).json()
  plates=[x for x in product.get('components',[]) if x.get('product_type')=='nameplates' or x.get('slug')=='leyenda-letter-holder']
  rows.append({'slug':item['slug'],'personalizable':product.get('is_personalizable'),'plates':plates})
 (out/'sets.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps([{'slug':r['slug'],'plates':[x['slug'] for x in r['plates']]} for r in rows]),flush=True)
 b=p.chromium.launch();page=b.new_page(viewport={'width':1440,'height':1000})
 page.goto('http://localhost:5173/ar/personalization?product='+rows[0]['slug'],wait_until='domcontentloaded',timeout=60000)
 page.wait_for_timeout(10000)
 print(page.locator('.signature-preview').inner_text(),flush=True)
 print(page.locator('.signature-preview img').evaluate_all('(es)=>es.map(e=>e.src)'),flush=True)
 page.locator('.signature-preview').screenshot(path=str(out/'before.png'))
 b.close()

