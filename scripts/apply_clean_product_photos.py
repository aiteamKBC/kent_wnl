"""Apply reviewed photo choices only; preserve all written product dimensions."""
import os,sys,json,hashlib,re
from pathlib import Path
from io import BytesIO
from urllib.parse import quote
import requests
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/clean-product-photos'
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from apps.catalog.models import Product,ProductImage
from apps.core.imaging import RENDITION_WIDTHS
from django.db import transaction
from django.core.serializers.json import DjangoJSONEncoder
before=json.loads((OUT/'before.json').read_text('utf8'));plan=json.loads((OUT/'plan.json').read_text('utf8'))
images={r['id']:r for r in before['ProductImage']}
for row in plan['changes']:
 if row['slug'] in ('doba-letter-opener','trust-brown-desk-clock'):
  chosen=images[908 if row['slug']=='doba-letter-opener' else 909]
  row.update(chosen_id=chosen['id'],chosen_image=chosen['image'])
  row['hidden_dimension_ids']+= [728 if row['slug']=='doba-letter-opener' else 136]

raw=(OUT/'lilac-brown-clock-clean.png').read_bytes()
name='products/clean-20261229/lilac-clock-'+hashlib.sha256(raw).hexdigest()[:12]+'.png'
storage=ProductImage._meta.get_field('image').storage
session=requests.Session();session.headers['apikey']=storage.key
if not storage.key.startswith('sb_secret_'):session.headers['Authorization']='Bearer '+storage.key
assets={name:raw};instance=ProductImage(image=name)
for size,width in RENDITION_WIDTHS.items():
 im=Image.open(BytesIO(raw));im.thumbnail((width,100000));stream=BytesIO();im.save(stream,'WEBP',quality=92)
 assets[getattr(instance,'image_'+size).name.replace('\\','/')]=stream.getvalue()
for key,data in assets.items():
 r=session.post(storage.base_url+'/storage/v1/object/'+quote(storage.bucket,safe='')+'/'+quote(key,safe='/'),data=data,headers={'Content-Type':'image/png' if key.endswith('.png') else 'image/webp','x-upsert':'false'},timeout=90)
 assert r.status_code in (200,201,400,409),r.status_code
 downloaded=session.get(storage.url(key),timeout=90);downloaded.raise_for_status();assert downloaded.content==data,key

with transaction.atomic():
 product=Product.objects.get(slug='lilac-brown-letter-holder-clock')
 new=ProductImage.objects.filter(product=product,image=name).first()
 if not new:
  new=ProductImage(product=product,finish_id=product.default_finish_id,image=name,alt='حامل الأظرف بساعة — ليلك بني',alt_ar='حامل الأظرف بساعة — ليلك بني',alt_en='Lilac brown envelope holder with clock',order=0,is_primary=True,is_visible=True)
  ProductImage.objects.bulk_create([new])
 plan['changes'].append({'product_id':product.pk,'slug':product.slug,'chosen_id':new.pk,'chosen_image':name,'hidden_dimension_ids':[1691,1692]})
 affected=[r['product_id'] for r in plan['changes']]
 hidden={i for r in plan['changes'] for i in r['hidden_dimension_ids']} - {908,909}
 ProductImage.objects.filter(id__in=hidden).update(is_visible=False,is_primary=False)
 ProductImage.objects.filter(product_id__in=affected).update(is_primary=False)
 for row in plan['changes']:
  assert ProductImage.objects.filter(id=row['chosen_id'],product_id=row['product_id'],image=row['chosen_image']).exists(),row['slug']
  ProductImage.objects.filter(id=row['chosen_id']).update(is_visible=True,is_primary=True,order=0)
 # Any custom card image referencing an annotated photograph must also be replaced.
 blocked_names={images[i]['image'] for i in hidden if i in images}
 for row in plan['changes']:
  Product.objects.filter(pk=row['product_id'],card_image__in=blocked_names).update(card_image=row['chosen_image'])

fields=['dimensions','dimensions_ar','dimensions_en','length_cm','width_cm','height_cm','diameter_cm','price_egp']
normal=lambda x:json.loads(json.dumps(x,cls=DjangoJSONEncoder))
old={r['id']:r for r in before['Product']}
for p in Product.objects.rewrite(False).values('id',*fields):
 assert all(normal(p[f])==old[p['id']][f] for f in fields),p['id']
(OUT/'applied.json').write_text(json.dumps({'changes':plan['changes'],'hidden_ids':sorted(hidden),'edited_photo':name,'written_dimensions_and_prices_unchanged':True},ensure_ascii=False,indent=2),'utf8')
print('Updated',len(plan['changes']),'products; hid',len(hidden),'annotated images; written sizes/prices unchanged.',flush=True)
