import os,sys,json
from pathlib import Path
sys.path.insert(0,'backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from apps.catalog.models import Product
from django.db import transaction
from django.core.serializers.json import DjangoJSONEncoder
out=Path('output/catalogue-revision2')
before=json.loads((out/'before.json').read_text(encoding='utf8'))
slugs={'doba-set','green-set','silver-v2-set','cardian-bino-set','quadrad-set'}
changes=[]
for p in before['products']:
 if p['slug'] not in slugs:continue
 values={}
 for base in ('description','short_description','materials'):
  for suffix in ('','_ar','_en'):
   k=base+suffix
   v=p[k].replace('خشب MDF','خشب اندونيسى فاخر').replace('سمك 8 مللي','سمك 1 سم').replace('MDF desk set','Premium Indonesian wood desk set').replace('8 mm thick','1 cm thick')
   if v!=p[k]:values[k]=v
 changes.append({'id':p['id'],'slug':p['slug'],'before':{k:p[k] for k in values},'after':values})
(out/'applied-description-plan.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf8')
with transaction.atomic():
 for c in changes:
  p=Product.all_objects.rewrite(False).select_for_update().get(pk=c['id'])
  assert all(p.__dict__[k]==v for k,v in c['before'].items())
  Product.all_objects.rewrite(False).filter(pk=p.pk).update(**c['after'])
after=json.loads(json.dumps(list(Product.all_objects.rewrite(False).values()),cls=DjangoJSONEncoder))
expected={p['id']:p for p in before['products']}
for c in changes:expected[c['id']].update(c['after'])
assert {p['id']:p for p in after}==expected
(out/'verified-after.json').write_text(json.dumps(after,ensure_ascii=False),encoding='utf8')
print('Verified five Cardian sets; every other product field unchanged')
