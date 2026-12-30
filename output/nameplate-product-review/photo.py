from pathlib import Path
import json
from playwright.sync_api import sync_playwright
rows=json.loads(Path('output/nameplate-product-review/sets.json').read_text(encoding='utf-8'))
print([(r['slug'],r['personalizable']) for r in rows if not r['plates']])
with sync_playwright() as p:
 req=p.request.new_context()
 url=rows[0]['plates'][0]['image']['original']
 res=req.get(url,timeout=60000);Path('output/nameplate-product-review/walnut.webp').write_bytes(res.body())
