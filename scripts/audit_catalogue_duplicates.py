"""Remove the confirmed duplicate from display and verify all listing identities.
The user requested no duplicates; retain all legitimate configuration stock records.
"""
import os,sys,json
from pathlib import Path
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/catalogue-full-review'
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from apps.catalog.models import Product,SetComponent
from apps.catalog.color_families import SET_LISTING_FAMILIES,COLOR_FAMILIES
from django.db import transaction
from django.core.serializers.json import DjangoJSONEncoder
with transaction.atomic():
 duplicate=Product.all_objects.select_for_update().get(slug='joooz-letter-holder')
 assert not SetComponent.objects.filter(piece=duplicate,set__is_archived=False).exists()
 backup=OUT/'duplicate-product-before.json'
 if not backup.exists():backup.write_text(json.dumps(list(Product.objects.filter(pk=duplicate.pk).rewrite(False).values(*[f.attname for f in Product._meta.fields])),ensure_ascii=False,indent=2,cls=DjangoJSONEncoder),'utf8')
 Product.all_objects.filter(pk=duplicate.pk).update(is_archived=True)
def fetch(params):
 url='http://localhost:5173/api/products/?'+params+'&page_size=48'
 found=[]
 while url:
  with urlopen(url,timeout=90) as r:data=json.load(r)
  found.extend(data['results']);url=data['next']
 return found
sets=fetch('type=full-sets&group_colors=1&sort=position')
def family(p):
 c=p['collection'];return SET_LISTING_FAMILIES.get(c['slug']) or c['color_family'] or next((k for k,v in COLOR_FAMILIES.items() if c['slug'] in v),c['slug'])
families=[family(p) for p in sets]
assert len(families)==len(set(families))==8,families
all_sets=fetch('type=full-sets&sort=position');assert len(all_sets)==24
pieces=fetch('pieces_only=1&group_colors=1')
identities=[tuple(sorted({p['slug'],*[v['slug'] for v in p.get('color_variants',[])]})) for p in pieces]
assert len(identities)==len(set(identities))
assert 'joooz-letter-holder' not in [p['slug'] for p in pieces]
out={'displayed_sets':len(sets),'preserved_set_configurations':len(all_sets),'families':families,'displayed_piece_groups':len(pieces),'duplicate_piece_groups':0,'archived_duplicate':'joooz-letter-holder','set_slugs':[p['slug'] for p in sets]}
(OUT/'duplicate-verification.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(out,ensure_ascii=False))
