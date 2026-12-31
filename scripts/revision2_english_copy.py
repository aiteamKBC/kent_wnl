import os,sys,json
from pathlib import Path
sys.path.insert(0,'backend');os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from apps.catalog.models import Product
from django.db import transaction
changes=[]
with transaction.atomic():
 for p in Product.objects.rewrite(False).select_for_update().filter(slug__in=['trust-set','trust-black-set','trust-brown-set','silver-set']):
  values={}
  for k in ['description_en','materials_en','short_description_en']:
   old=p.__dict__[k];new=old.replace('Wood: MDF with a coordinated finish and rounded edges, 1 cm thick.', 'Wood: premium Indonesian wood with a coordinated finish and rounded edges, 1 cm thick.')
   if old!=new:values[k]=new
  changes.append({'slug':p.slug,'before':{k:p.__dict__[k] for k in values},'after':values})
  Product.objects.rewrite(False).filter(pk=p.pk).update(**values)
Path('output/catalogue-revision2/english-followup.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf8')
print('English specifications aligned for four Trust sets; original PDF MDF introduction retained.')
