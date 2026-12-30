import os,sys,json
from pathlib import Path
sys.path.insert(0,str(Path('backend').resolve()))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
os.environ['DB_POOL_ENABLED']='False'
import django
django.setup()
from django.db import connection,transaction
from apps.catalog.models import Product,Collection,SetComponent
from django.core.serializers.json import DjangoJSONEncoder
with transaction.atomic():
 with connection.cursor() as c:
  c.execute('SET TRANSACTION READ ONLY')
  c.execute('SET LOCAL statement_timeout = 30000')
 data={'products':list(Product.all_objects.order_by('id').values('id','name','slug','collection_id','is_archived','is_active','is_full_set')),'collections':list(Collection.all_objects.order_by('id').values('id','name','slug','is_archived','is_active','color_family')),'components':list(SetComponent.objects.values('id','set_id','piece_id','finish_id','quantity')),'related':list(Product.related_products.through.objects.values())}
Path('output/archive-review-20261226/source.json').write_text(json.dumps(data,ensure_ascii=False,indent=2,cls=DjangoJSONEncoder),encoding='utf8')
print({k:len(v) for k,v in data.items()})
