"""Read-only full catalog backup for the final reference migration."""
import os, sys, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django
django.setup()
from django.db import connection,transaction
from django.core.serializers.json import DjangoJSONEncoder
from apps.catalog.models import Collection,ProductType,Finish,Product,ProductImage,SetComponent,CrystalProduct,CrystalImage
from apps.core.models import HomeSection,HomeSectionItem,CataloguePage,CataloguePhoto
out=ROOT/'output/catalog-reference-20261227'
out.mkdir(exist_ok=True,parents=True)
dest=out/'database-before-full.json'
assert not dest.exists(), 'Never overwrite the original backup'
with transaction.atomic():
    with connection.cursor() as cursor:
        cursor.execute('SET TRANSACTION READ ONLY')
    data={}
    for model in [Collection,ProductType,Finish,Product,ProductImage,SetComponent,CrystalProduct,CrystalImage,
                  Product.finishes.through,Product.related_products.through,HomeSection,HomeSectionItem,
                  HomeSection.products.through,CataloguePage,CataloguePhoto]:
        qs=getattr(model,'all_objects',model.objects).order_by('pk')
        if hasattr(qs,'rewrite'):
            qs=qs.rewrite(False)
        data[model.__name__]=list(qs.values(*[f.name for f in model._meta.concrete_fields]))
dest.write_text(json.dumps(data,ensure_ascii=False,indent=2,cls=DjangoJSONEncoder),encoding='utf-8')
print({k:len(v) for k,v in data.items()})
print(json.dumps([{'id':p['id'],'slug':p['slug'],'name':p['name_ar'],'active':p['is_active'],
                  'archived':p['is_archived'],'collection':p['collection'],'count':p['piece_count']}
                 for p in data['Product'] if p['is_full_set']],ensure_ascii=False))
