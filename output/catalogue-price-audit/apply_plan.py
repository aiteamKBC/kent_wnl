import json, os, sys
from decimal import Decimal
from pathlib import Path
from datetime import date, datetime

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django
django.setup()
from django.db import transaction
from django.utils import timezone
from apps.catalog.models import Product,CrystalProduct

OUT=ROOT/'output/catalogue-price-audit'
plan=json.loads((OUT/'change-plan.json').read_text('utf8'))
models={'Product':Product,'CrystalProduct':CrystalProduct}
allowed={'name','name_ar','name_en','price','price_egp','show_price','materials','materials_ar','materials_en','short_description','short_description_ar','short_description_en','description','description_ar','description_en','subtitle','subtitle_ar','subtitle_en','piece_count'}
def normal(v):
 if isinstance(v,(Decimal,date,datetime)):return str(v)
 return v
counts={name:model.objects.count() for name,model in models.items()}
with transaction.atomic():
 for change in plan:
  model=models[change['model']]
  qs=model.objects.all()
  if hasattr(qs,'rewrite'):qs=qs.rewrite(False)
  fields=change['after']
  assert set(fields)<=allowed
  obj=qs.select_for_update().get(pk=change['pk'],slug=change['slug'])
  for key,expected in change['before'].items():
   actual=normal(obj.__dict__[key])
   assert actual==expected,(change['slug'],key,'concurrent edit; aborting')
  for key,value in fields.items():
   model._meta.get_field(key).clean(value,obj)
  qs.filter(pk=obj.pk).update(**fields,updated_at=timezone.now())
 for name,model in models.items():assert model.objects.count()==counts[name]
 for change in plan:
  qs=models[change['model']].objects.all()
  if hasattr(qs,'rewrite'):qs=qs.rewrite(False)
  obj=qs.get(pk=change['pk'])
  for key,expected in change['after'].items():assert normal(obj.__dict__[key])==expected,(change['slug'],key)
(OUT/'applied.json').write_text(json.dumps({'rows':len(plan),'counts_before_and_after':counts,'changes':plan},ensure_ascii=False,indent=2),'utf8')
print('Applied and read back',len(plan),'existing records atomically. Counts unchanged:',counts)
