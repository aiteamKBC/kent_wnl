"""Apply only explicitly printed prices; preserve descriptions, images and inventory."""
import os,sys,json
from pathlib import Path
from decimal import Decimal
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/latest-catalogue-audit'
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from apps.catalog.models import Product,CrystalProduct
from django.db import transaction
from django.utils import timezone
before=json.loads((OUT/'before.json').read_text('utf8'))
expected={}
def add(slugs,price,count,page):
 for slug in slugs.split():expected[slug]={'price':price,'count':count,'page':page}
add('joooz-set',26000,13,6)
add('trust-set trust-black-set silver-set',9000,11,9)
add('trust-brown-set',10500,11,12)
add('doba-set green-set silver-v2-set cardian-bino-set quadrad-set',8000,12,14)
add('leyenda-brown-set',15500,13,22)
add('leyenda-set leyenda-black-set leyenda-brown-oval-set leyenda-brown-nameplate-set',16500,14,22)
add('leyenda-black-crystal-set leyenda-brown-crystal-set',17000,14,22)
add('lilac-set lilac-brown-set',12000,12,24)
add('lilac-clock-set lilac-brown-clock-set',12500,12,26)
add('linora-set',14000,10,28)
add('velora-set',14000,11,31)
add('refinado-set',11500,12,34)
old={r['slug']:r for r in before['Product']}
changes=[]
for slug,values in expected.items():
 p=old[slug];assert p['piece_count']==values['count'],slug
 if Decimal(p['price_egp'])!=values['price']:
  changes.append({'slug':slug,'id':p['id'],'name':p['name_ar'],'before':p['price_egp'],'after':f"{values['price']:.2f}",'page':values['page']})
(OUT/'price-plan.json').write_text(json.dumps({'source_sha256':'6cec112a44b43af5d5524709cfa2910a7e37151b90c287ee4692ea74ebd49ade','changes':changes,'expected':expected},ensure_ascii=False,indent=2),'utf8')
with transaction.atomic():
 for c in changes:
  p=Product.objects.select_for_update().get(pk=c['id'],slug=c['slug'])
  assert p.price_egp==Decimal(c['before']),c['slug']
  Product.objects.filter(pk=p.pk).update(price_egp=Decimal(c['after']),updated_at=timezone.now())
 for slug,e in expected.items():
  p=Product.objects.get(slug=slug);assert p.price_egp==e['price'] and p.piece_count==e['count']
protected=['description','description_ar','description_en','short_description','short_description_ar','short_description_en','materials','materials_ar','materials_en','dimensions','dimensions_ar','dimensions_en','is_active','is_archived']
for p in Product.objects.rewrite(False).values('slug',*protected):
 assert all(p[k]==old[p['slug']][k] for k in protected),p['slug']
(OUT/'prices-applied.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),'utf8')
print('Updated',len(changes),'prices; verified all',len(expected),'set configurations. All descriptions, measurements and visibility unchanged.')
