import json,hashlib
from pathlib import Path
p=Path('output/card-style-review')
a=json.loads((p/'before.json').read_text());b=json.loads((p/'after.json').read_text());diff=[]
for x,y in zip(a['views'],b['views']):
 key=[y[k] for k in ('theme','lang','route','width')]
 for group,fields in [('cards',['w','h','padding','radius','buttons']),('protected',['bg','border','shadow','padding','radius']),('media',['w','h','bg','padding']),('images',['w','h','fit','pos','padding','filter','blend'])]:
  if len(x[group])!=len(y[group]):diff.append([key,group,'count',len(x[group]),len(y[group])]);continue
  for i,(u,v) in enumerate(zip(x[group],y[group])):
   for f in fields:
    if u[f]!=v[f]:diff.append([key,group,i,f,u[f],v[f]])
 if x['swatches']!=y['swatches']:diff.append([key,'swatches'])
assets=json.loads((p/'assets-before.json').read_text());changed=[f for f,h in assets.items() if hashlib.sha256(Path(f).read_bytes()).hexdigest()!=h]
r={'views':len(b['views']),'differences':diff,'runtime_errors':b['errors'],'overflow':[[v[k] for k in ('theme','lang','route','width')] for v in b['views'] if v['overflow']],'asset_count':len(assets),'changed_assets':changed}
(p/'comparison.json').write_text(json.dumps(r,indent=2));print(json.dumps(r)[:9000])
