import json,re,os,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import requests
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/clean-product-photos'
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from django.core.files.storage import default_storage
d=json.loads((OUT/'before.json').read_text('utf8'));plan=json.loads((OUT/'plan.json').read_text('utf8'))
chosen={r['chosen_id'] for r in plan['changes']};bad={i for r in plan['changes'] for i in r['hidden_dimension_ids']}|{136,728,1691,1692}
p={r['id']:r for r in d['Product']};cs={r['id']:r for r in d['Collection']};rows=[]
for r in d['ProductImage']:
 product=p.get(r['product_id'])
 if not product or not product['is_active'] or not cs[product['collection_id']]['is_active']:continue
 if r['id'] in (908,909) or (r['is_visible'] and r['id'] not in chosen|bad):rows.append({'id':'P'+str(r['id']),'slug':product['slug'],'image':r['image'],'url':r['image_url']})
cp={r['id']:r for r in d['CrystalProduct']}
for r in d['CrystalImage']:
 if r['is_visible'] and cp[r['product_id']]['is_active']:rows.append({'id':'C'+str(r['id']),'slug':cp[r['product_id']]['slug'],'image':r['image']})
for r in cp.values():
 if r['is_active'] and r['cover']:rows.append({'id':'cover'+str(r['id']),'slug':r['slug'],'image':r['cover']})
def fetch(r):
 path=OUT/('extra-'+r['id']+'.jpg');r['preview']=str(path)
 if path.exists():return
 url=default_storage.url(r['image']) if r['image'] else r['url'];response=requests.get(url,timeout=60);response.raise_for_status()
 im=Image.open(BytesIO(response.content));im.thumbnail((340,220))
 if im.mode=='RGBA':
  bg=Image.new('RGB',im.size,'#eee');bg.paste(im,mask=im.getchannel('A'));im=bg
 im.convert('RGB').save(path,quality=90)
with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(fetch,rows))
for start in range(0,len(rows),16):
 sheet=Image.new('RGB',(1400,1000),'#eee9df');draw=ImageDraw.Draw(sheet)
 for j,r in enumerate(rows[start:start+16]):
  im=Image.open(r['preview']);im.thumbnail((340,210));x=j%4*350;y=j//4*250
  sheet.paste(im,(x+(350-im.width)//2,y));draw.text((x+4,y+215),r['id']+' '+r['slug'],fill='black')
 sheet.save(OUT/f'extra-sheet-{start//16+1}.jpg',quality=90)
(OUT/'extra-review.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
print('Prepared remaining photo review:',len(rows),'images',flush=True)
