import os,sys,json
from catalog_scope import published_catalog
from pathlib import Path
sys.path.insert(0,str(Path('backend').resolve()))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django
django.setup()
from django.db import connection,transaction
from apps.catalog.models import Product,Collection,ProductType,Finish,CrystalProduct,SetComponent
from django.core.serializers.json import DjangoJSONEncoder
out=Path('output/catalog-classification-20261226')
with transaction.atomic():
 if connection.vendor=='postgresql':
  with connection.cursor() as c:
   c.execute('SET TRANSACTION READ ONLY')
   c.execute('SET LOCAL statement_timeout = 30000')
 data={}
 for model in (Product,Collection,ProductType,Finish,CrystalProduct,SetComponent):
  manager=getattr(model,'all_objects',model.objects)
  data[model.__name__]=list(manager.order_by('pk').values())
 data['ProductFinishes']=list(Product.finishes.through.objects.order_by('pk').values())
data=published_catalog(data)
(out/'catalog-snapshot.json').write_text(json.dumps(data,ensure_ascii=False,indent=2,cls=DjangoJSONEncoder),encoding='utf-8')
print({k:len(v) for k,v in data.items()})
