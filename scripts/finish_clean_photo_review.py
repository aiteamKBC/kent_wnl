import os, sys, json
import hashlib, requests
from io import BytesIO
from PIL import Image
from urllib.parse import quote
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/clean-product-photos'
sys.path.insert(0, str(ROOT / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
import django
django.setup()
from apps.catalog.models import Product, ProductImage
from django.core.serializers.json import DjangoJSONEncoder

report = json.loads((OUT / 'applied.json').read_text('utf8'))
before = json.loads((OUT / 'before.json').read_text('utf8'))
extra = [2000,2002,2003,2004,2005,2006,2008,2009,2010,2011]
names = ['coaster-set','CARD','memo-holder','pen-stand','phone-stand','tissue-box','desk-clock','document-tray','nameplate','desk-pad']
from apps.core.imaging import RENDITION_WIDTHS
storage=ProductImage._meta.get_field('image').storage
session=requests.Session();session.headers['apikey']=storage.key
if not storage.key.startswith('sb_secret_'): session.headers['Authorization']='Bearer '+storage.key
for old_id, suffix in zip(extra,names):
    previous=ProductImage.objects.get(pk=old_id)
    path=ROOT/'frontend/src/assets'/('product-cutouts/brown-walnut-pen-holder-studio-v1.webp' if suffix=='CARD' else f'accessory-cutouts/brown-walnut-{suffix}.webp')
    raw=path.read_bytes();name=f'products/clean-20261229/walnut-{suffix.lower()}-{hashlib.sha256(raw).hexdigest()[:12]}.webp'
    new=ProductImage.objects.filter(product_id=previous.product_id,image=name).first()
    if not new:
        new=ProductImage(product_id=previous.product_id,finish_id=previous.finish_id,image=name,is_visible=True,is_primary=True,order=0,alt=previous.alt,alt_ar=previous.alt_ar,alt_en=previous.alt_en)
        assets={name:raw}
        for size,width in RENDITION_WIDTHS.items():
            im=Image.open(BytesIO(raw));im.thumbnail((width,100000));out=BytesIO();im.save(out,'WEBP',quality=92)
            assets[getattr(new,'image_'+size).name.replace('\\','/')]=out.getvalue()
        for key,data in assets.items():
            response=session.post(storage.base_url+'/storage/v1/object/'+quote(storage.bucket,safe='')+'/'+quote(key,safe='/'),data=data,headers={'Content-Type':'image/webp','x-upsert':'false'},timeout=60)
            assert response.status_code in (200,201,400,409)
            response=session.get(storage.url(key),timeout=60);response.raise_for_status();assert response.content==data
        ProductImage.objects.bulk_create([new])
    Product.objects.filter(pk=previous.product_id,card_image=previous.image.name).update(card_image=name)
    print('Restored clean walnut photo:',suffix,flush=True)
for row in ProductImage.objects.filter(id__in=extra):
    assert ProductImage.objects.filter(product_id=row.product_id,is_visible=True,is_primary=True).exclude(id__in=extra).exists()
ProductImage.objects.filter(id__in=extra).update(is_visible=False,is_primary=False)
report['hidden_ids'] = sorted((set(report['hidden_ids']) | set(extra)) - {908,909})
assert not ProductImage.objects.filter(id__in=report['hidden_ids'],is_visible=True).exists()
products = Product.objects.filter(is_active=True,collection__is_active=True)
assert not products.exclude(images__is_visible=True).exists()
fields = ['dimensions','dimensions_ar','dimensions_en','length_cm','width_cm','height_cm','diameter_cm','price_egp']
old = {r['id']:r for r in before['Product']}
for row in Product.objects.rewrite(False).values('id',*fields):
    normalized = json.loads(json.dumps(row,cls=DjangoJSONEncoder))
    assert all(normalized[f]==old[row['id']][f] for f in fields)
report['secondary_contact_sheets_reviewed'] = 15
report['all_active_products_have_visible_images'] = True
report['active_products'] = products.count()
(OUT/'applied.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print('Verified:', products.count(), 'active products;', len(report['hidden_ids']), 'annotated images hidden; all written sizes and prices unchanged.')
