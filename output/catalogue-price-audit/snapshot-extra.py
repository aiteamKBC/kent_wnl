import os,sys,json
from pathlib import Path
root=Path.cwd();sys.path.insert(0,str(root/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from django.core.serializers import serialize
from apps.catalog.models import Product,Collection,Finish,CrystalProduct,SetComponent,ProductImage
out=root/'output/catalogue-price-audit'
for model in [Product,Collection,Finish,CrystalProduct,SetComponent,ProductImage]:
 qs=model.objects.all()
 (out/(model.__name__+'-before.json')).write_text(serialize('json',qs,ensure_ascii=False),'utf8')
 print(model.__name__,qs.count())
print('active products',Product.objects.filter(is_active=True).count())
