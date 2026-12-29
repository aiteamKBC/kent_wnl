"""Restore the PDF p7 letter opener using its embedded source image.
Keep the duplicate pen-cup product for the user's extras decision.
"""
import os,sys,json
from io import BytesIO
from urllib.parse import quote
import requests
from PIL import Image
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from django.core.files.base import ContentFile
from django.db import transaction
from apps.catalog.models import Product,ProductImage,SetComponent
out=ROOT/'output/catalogue-full-review'
owner=Product.objects.get(slug='joooz-set')
template=Product.objects.get(slug='linora-letter-opener')
storage=ProductImage._meta.get_field('image').storage
name='products/catalogue-source/walnut-letter-opener-page07-v2.png'
raw=(out/'walnut-source/11.png').read_bytes()
if not storage.exists(name):assert storage.save(name,ContentFile(raw))==name
with transaction.atomic():
 piece,created=Product.objects.get_or_create(slug='joooz-letter-opener',defaults={'name':'سكين فتح الأظرف','name_ar':'سكين فتح الأظرف','name_en':'Letter opener','collection':owner.collection,'product_type':template.product_type,'default_finish':owner.default_finish,'is_active':True,'show_price':False,'is_purchasable':False})
 if not piece.images.exists():ProductImage.objects.create(product=piece,image=name,alt='سكين فتح الأظرف — صفحة ٧ من الكتالوج',is_primary=True)
 else:ProductImage.objects.filter(product=piece,is_primary=True).update(image=name)
 duplicate=SetComponent.objects.filter(set=owner,piece__slug='joooz-letter-holder')
 before=list(duplicate.values())
 if before:
  # Correct the erroneous set membership; the original product remains active.
  duplicate.update(piece=piece)
 else:SetComponent.objects.get_or_create(set=owner,piece=piece,defaults={'quantity':1,'order':10})
(out/'walnut-source-restored.json').write_text(json.dumps({'product_id':piece.pk,'created':created,'source_page':7,'embedded_image':'X46.png','old_membership':before,'duplicate_product_preserved':'joooz-letter-holder'},indent=2),'utf8')
for size in ('thumb','card','large','zoom'):
 image=ProductImage.objects.get(product=piece,is_primary=True)
 rendition=getattr(image,'image_'+size)
 from apps.core.imaging import RENDITION_WIDTHS
 im=Image.open(BytesIO(raw));im.thumbnail((RENDITION_WIDTHS[size],100000))
 buffer=BytesIO();im.save(buffer,'WEBP',quality=90);data=buffer.getvalue()
 key=rendition.name.replace('\\','/')
 session=requests.Session();session.headers['apikey']=storage.key
 if not storage.key.startswith('sb_secret_'):session.headers['Authorization']='Bearer '+storage.key
 response=session.post(storage.base_url+'/storage/v1/object/'+quote(storage.bucket,safe='')+'/'+quote(key,safe='/'),data=data,headers={'Content-Type':'image/webp','x-upsert':'true'},timeout=60)
 response.raise_for_status()
 downloaded=session.get(storage.url(key)+'?verify=20261229',timeout=60);downloaded.raise_for_status()
 assert downloaded.content==data,(size,len(downloaded.content),len(data))
print('Restored walnut letter opener and all four image sizes from PDF; extra product retained.')
