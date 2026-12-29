import os,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django
django.setup()
from django.db import transaction
from apps.catalog.models import Product
from django.utils import timezone
prices={'leyenda-set':'16000.00','leyenda-black-set':'16000.00','leyenda-black-crystal-set':'16500.00','lilac-clock-set':'12000.00'}
changes=[]
with transaction.atomic():
 for slug,price in prices.items():
  obj=Product.objects.select_for_update().get(slug=slug)
  changes.append({'slug':slug,'before':str(obj.price_egp) if obj.price_egp is not None else None,'after':price})
  Product.objects.filter(pk=obj.pk).update(price_egp=price,show_price=True,updated_at=timezone.now())
 for slug,price in prices.items():assert str(Product.objects.get(slug=slug).price_egp)==price
(ROOT/'output/catalogue-price-audit/configuration-prices-applied.json').write_text(json.dumps(changes,indent=2),'utf8')
print('Verified configuration prices:',len(changes))

