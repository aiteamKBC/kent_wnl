import json,urllib.request,re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
out=Path('output/catalog-cutout-review');products=json.loads((out/'live-products.json').read_text('utf8'))
def fetch(p):
 with urllib.request.urlopen(f"http://localhost:5173/api/products/{p['slug']}/?lang=ar",timeout=60) as r:return json.load(r)
details=[]
with ThreadPoolExecutor(3) as pool:
 for detail in pool.map(fetch,products):
  details.append(detail)
  if len(details)%40==0:print('Audited',len(details),flush=True)
(out/'live-details.json').write_text(json.dumps(details),encoding='utf8')
keys=sorted(set(re.findall(r'products/reference-20261227/([a-f0-9]{32})',json.dumps(details))))
(out/'live-image-keys.json').write_text(json.dumps(keys),encoding='utf8')
print('Live photographs',len(keys),flush=True)
