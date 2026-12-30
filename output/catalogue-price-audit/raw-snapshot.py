import os,sys,json
from pathlib import Path
root=Path.cwd();sys.path.insert(0,str(root/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from apps.catalog.models import Product,CrystalProduct
from django.core.serializers.json import DjangoJSONEncoder
out=root/'output/catalogue-price-audit';plan=json.loads((out/'change-plan.json').read_text('utf8'))
raw={}
for model in [Product,CrystalProduct]:
 qs=model.objects.all()
 if hasattr(qs,'rewrite'):qs=qs.rewrite(False)
 raw[model.__name__]={str(p.pk):{k:v for k,v in p.__dict__.items() if k!='_state'} for p in qs}
(out/'raw-before.json').write_text(json.dumps(raw,cls=DjangoJSONEncoder,ensure_ascii=False,indent=2),'utf8')
raw=json.loads((out/'raw-before.json').read_text('utf8'));diff=[]
for c in plan:
 for key,before in c['before'].items():
  actual=raw[c['model']][str(c['pk'])][key]
  if actual!=before:diff.append({'slug':c['slug'],'key':key,'serialized':before,'raw':actual})
(out/'snapshot-differences.json').write_text(json.dumps(diff,ensure_ascii=False,indent=2),'utf8')
print('mismatches',len(diff),'fields',sorted(set(x['key'] for x in diff)))
