import os,sys,json
from pathlib import Path
sys.path.insert(0,'backend'); os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django; django.setup()
from apps.catalog.models import Product
from django.db import transaction
from django.core.serializers.json import DjangoJSONEncoder
out=Path('output/catalogue-revision2')
before=json.loads(json.dumps(list(Product.all_objects.rewrite(False).values()),cls=DjangoJSONEncoder))
(out/'before-final-copy.json').write_text(json.dumps(before,ensure_ascii=False),encoding='utf8')
fields=[b+s for b in ('description','short_description','materials') for s in ('','_ar','_en')]
changes=[]
for p in before:
 if not p['is_full_set'] or not p['is_active'] or p['is_archived']:continue
 values={}
 for k in fields:
  v=p[k] or ''
  v='\n'.join(x.strip() for x in v.splitlines() if x.strip())
  if p['slug'] in ('green-set','silver-v2-set','cardian-bino-set') and k.startswith('description'):
   v='\n'.join(v.splitlines()[1:])
  v=v.replace('الخشب: خشب صناعي MDF بتشطيب متناسق وحواف مستديرة. سمك 1 سم.', 'الخشب: خشب اندونيسى فاخر بتشطيب متناسق وحواف مستديرة. سمك 1 سم.')
  v=v.replace('Wood: MDF with a coordinated finish and rounded edges. Thickness: 1 cm.', 'Wood: premium Indonesian wood with a coordinated finish and rounded edges. Thickness: 1 cm.')
  if v!=p[k]:values[k]=v
 if values:changes.append({'id':p['id'],'slug':p['slug'],'before':{k:p[k] for k in values},'after':values})
(out/'final-copy-plan.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf8')
with transaction.atomic():
 for c in changes:
  p=Product.all_objects.rewrite(False).select_for_update().get(pk=c['id'])
  assert all(p.__dict__[k]==v for k,v in c['before'].items())
  Product.all_objects.rewrite(False).filter(pk=p.pk).update(**c['after'])
after=json.loads(json.dumps(list(Product.all_objects.rewrite(False).values()),cls=DjangoJSONEncoder))
expected={p['id']:p for p in before}
for c in changes:expected[c['id']].update(c['after'])
assert {p['id']:p for p in after}==expected
(out/'final-copy-verified.json').write_text(json.dumps(after,ensure_ascii=False),encoding='utf8')
print('Verified description-only changes:',len(changes))
print(next(p['materials_en'] for p in after if p['slug']=='trust-set'))
