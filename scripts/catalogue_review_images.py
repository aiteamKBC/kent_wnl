"""Read current product images into labelled review sheets; never modify inventory."""
import os,sys,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import requests
from PIL import Image,ImageOps,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from django.core.files.storage import default_storage
OUT=ROOT/'output/catalogue-full-review';CACHE=OUT/'thumbs';CACHE.mkdir(exist_ok=True)
x=json.loads((OUT/'before.json').read_text('utf8'));cs={c['id']:c for c in x['Collection']}
rows=[]
for model,images in [('Product','ProductImage'),('CrystalProduct','CrystalImage')]:
 for p in x[model]:
  if not p['is_active'] or p.get('is_archived'):continue
  if model=='Product' and not cs[p['collection_id']]['is_active']:continue
  fk='product_id'
  candidates=[i for i in x[images] if i[fk]==p['id'] and i.get('is_visible',True)]
  candidates.sort(key=lambda i:(not i.get('is_primary',False),i['order'],i['id']))
  im=candidates[0] if candidates else {}
  name=im.get('image') or p.get('card_image')
  url=default_storage.url(name) if name else im.get('image_url')
  rows.append({'model':model,'id':p['id'],'slug':p['slug'],'name':p.get('name_ar'),'url':url,'collection':cs[p['collection_id']]['slug'] if model=='Product' else 'crystals','path':str(CACHE/f"{model}-{p['id']}.jpg")})
def fetch(r):
 target=Path(r['path'])
 if target.exists():return
 try:
  if not r['url']:return
  response=requests.get(r['url'],timeout=35);response.raise_for_status()
  im=Image.open(BytesIO(response.content)).convert('RGB');im.thumbnail((500,360));im.save(target,quality=85)
 except Exception as e:r['error']=type(e).__name__
with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(fetch,rows))
(OUT/'images.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
for coll in dict.fromkeys(r['collection'] for r in rows):
 group=[r for r in rows if r['collection']==coll]
 canvas=Image.new('RGB',(1500,((len(group)+3)//4)*270),'#eee9df');draw=ImageDraw.Draw(canvas)
 for i,r in enumerate(group):
  xx=i%4*375;yy=i//4*270
  if Path(r['path']).exists():
   im=Image.open(r['path']);im.thumbnail((365,225));canvas.paste(im,(xx+(375-im.width)//2,yy))
  draw.text((xx+6,yy+230),r['slug'],fill='black')
 canvas.save(OUT/f'sheet-{coll}.jpg',quality=90)
print('Prepared',len(rows),'images, errors',sum('error' in r for r in rows))
