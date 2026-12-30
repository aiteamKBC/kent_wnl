import os,sys,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import requests
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/latest-catalogue-audit';(OUT/'images').mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from django.core.files.storage import default_storage
data=json.loads((OUT/'before.json').read_text('utf8'));collections={c['id']:c for c in data['Collection']}
rows=[]
for p in data['Product']:
 c=collections[p['collection_id']]
 if not (p['is_active'] and not p['is_archived'] and c['is_active'] and not c['is_archived']):continue
 images=sorted([i for i in data['ProductImage'] if i['product_id']==p['id'] and i['is_visible']],key=lambda i:(not i['is_primary'],i['order'],i['id']))
 assert images,p['slug']
 i=images[0];key=p['card_image'] or i['image']
 rows.append({'slug':p['slug'],'name':p['name_ar'],'group':'sets' if p['is_full_set'] else c['slug'],'image_id':i['id'],'image':key,'url':default_storage.url(key) if key else i['image_url'],'preview':str(OUT/'images'/f"p-{p['id']}-{i['id']}.jpg")})
for c in data['CrystalProduct']:
 if c['is_active']:rows.append({'slug':c['slug'],'name':c['name_ar'],'group':'crystals','url':default_storage.url(c['cover']),'image':c['cover'],'preview':str(OUT/'images'/f"c-{c['id']}.jpg")})
def download(r):
 path=Path(r['preview'])
 if path.exists():return
 response=requests.get(r['url'],timeout=60);response.raise_for_status()
 im=Image.open(BytesIO(response.content)).convert('RGBA');im.thumbnail((310,210));bg=Image.new('RGB',im.size,'#d8c4ab');bg.paste(im,mask=im.getchannel('A'));bg.save(path,quality=90)
with ThreadPoolExecutor(max_workers=8) as pool:
 for n,_ in enumerate(pool.map(download,rows),1):
  if n%40==0:print('Reviewed source downloaded',n,flush=True)
for group in dict.fromkeys(r['group'] for r in rows):
 selected=[r for r in rows if r['group']==group]
 sheet=Image.new('RGB',(1280,((len(selected)+3)//4)*245),'#f2e9db');draw=ImageDraw.Draw(sheet)
 for n,r in enumerate(selected):
  im=Image.open(r['preview']);x=n%4*320;y=n//4*245;sheet.paste(im,(x+(320-im.width)//2,y));draw.text((x+3,y+213),r['slug'],fill='black')
 sheet.save(OUT/f'website-{group}.jpg',quality=92)
(OUT/'images.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
print('Prepared',len(rows),'current product images for comparison.')
