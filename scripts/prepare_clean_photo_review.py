"""Prepare a reversible photo-only plan and a visual review; no inventory writes."""
import os,sys,json,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import requests
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/clean-product-photos';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from apps.catalog.models import Product,ProductImage,Collection,CrystalProduct,CrystalImage
from django.core.serializers.json import DjangoJSONEncoder
from django.core.files.storage import default_storage
snapshot={m.__name__:list(m.objects.rewrite(False).values(*[f.attname for f in m._meta.fields])) if hasattr(m.objects,'rewrite') else list(m.objects.values()) for m in (Product,ProductImage,Collection,CrystalProduct,CrystalImage)}
(OUT/'before.json').write_text(json.dumps(snapshot,ensure_ascii=False,indent=2,cls=DjangoJSONEncoder),'utf8')
manifest=json.loads((ROOT/'output/catalog-cutout-review/inventory.json').read_text('utf8'))
dimension_keys={x['key'] for x in manifest if x['kind']=='dimensions'}
def annotated(image):
 text=' '.join(str(image.get(k) or '') for k in ('alt','alt_ar','alt_en','image','image_url'))
 return bool(re.search(r'dimensions|measurement|مقاس|أبعاد|ابعاد',text,re.I)) or Path(image['image']).stem in dimension_keys
collections={x['id']:x for x in snapshot['Collection']}
products=[p for p in snapshot['Product'] if p['is_active'] and not p['is_archived'] and collections[p['collection_id']]['is_active']]
plan=[];missing=[];all_rows=[]
for p in products:
 rows=[x for x in snapshot['ProductImage'] if x['product_id']==p['id']]
 bad=[x for x in rows if annotated(x)]
 clean=[x for x in rows if not annotated(x) and (x['image'] or x['image_url'])]
 clean.sort(key=lambda x:(not (x['is_visible'] and x['is_primary']),not x['is_visible'],'reference-20261227' not in x['image'],'Kent-' not in x['image'],x['order'],x['id']))
 if not clean:
  if bad:missing.append(p['slug'])
  continue
 chosen=clean[0]
 entry={'product_id':p['id'],'slug':p['slug'],'collection':collections[p['collection_id']]['slug'],'chosen_id':chosen['id'],'chosen_image':chosen['image'],'url':default_storage.url(chosen['image']) if chosen['image'] else chosen['image_url'],'hidden_dimension_ids':[x['id'] for x in bad],'changed':bool(any(x['is_visible'] for x in bad)),'finish_id':chosen['finish_id']}
 all_rows.append(entry)
 if entry['changed']:plan.append(entry)
for r in plan:
 r['preview']=str(OUT/f"photo-{r['product_id']}.jpg")
def download(r):
 path=Path(r['preview'])
 if path.exists():return
 response=requests.get(r['url'],timeout=60);response.raise_for_status()
 im=Image.open(BytesIO(response.content));im.thumbnail((420,300))
 if im.mode=='RGBA':
  bg=Image.new('RGB',im.size,'#eeeeee');bg.paste(im,mask=im.getchannel('A'));im=bg
 im.convert('RGB').save(path,quality=88)
with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(download,plan))
for collection in dict.fromkeys(x['collection'] for x in plan):
 rows=[x for x in plan if x['collection']==collection]
 sheet=Image.new('RGB',(1400,((len(rows)+3)//4)*250),'#eee9df');draw=ImageDraw.Draw(sheet)
 for i,r in enumerate(rows):
  im=Image.open(r['preview']);im.thumbnail((340,210));x=i%4*350;y=i//4*250
  sheet.paste(im,(x+(350-im.width)//2,y));draw.text((x+5,y+214),r['slug'],fill='black')
 sheet.save(OUT/f'{collection}.jpg',quality=90)
(OUT/'plan.json').write_text(json.dumps({'changes':plan,'missing_clean_photo':missing,'all_products':all_rows},ensure_ascii=False,indent=2),'utf8')
print('Prepared',len(plan),'photo replacements. Missing clean source:',missing,flush=True)
