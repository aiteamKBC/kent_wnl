"""Read-only inventory snapshot for the final supplied catalogue revision."""
import os,sys,json,hashlib,unicodedata
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/latest-catalogue-audit';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from apps.catalog.models import Product,ProductImage,Collection,SetComponent,CrystalProduct,CrystalImage
from apps.core.models import Catalogue,CataloguePage
from django.core.serializers.json import DjangoJSONEncoder
snapshot={}
for model in (Product,ProductImage,Collection,SetComponent,CrystalProduct,CrystalImage,Catalogue,CataloguePage):
 manager=getattr(model,'all_objects',model.objects)
 qs=manager.rewrite(False) if hasattr(manager,'rewrite') else manager.all()
 snapshot[model.__name__]=list(qs.values(*[f.attname for f in model._meta.fields]))
(OUT/'before.json').write_text(json.dumps(snapshot,ensure_ascii=False,indent=2,cls=DjangoJSONEncoder),'utf8')
source=next(Path('G:/Downloads').glob('*8 Collection Review (1).pdf'))
digest=hashlib.file_digest(source.open('rb'),'sha256').hexdigest()
manifest=json.loads((ROOT/'output/book-reference/book/manifest.json').read_text('utf8'))
assert digest==manifest['source_sha256']
texts=json.loads((ROOT/'output/book-reference/book/pdf-text.json').read_text('utf8'))
(OUT/'source-text.txt').write_text('\n\n'.join(f"PAGE {i+1}\n"+unicodedata.normalize('NFKC',p['text']) for i,p in enumerate(texts)),'utf8')
sets=[{k:p[k] for k in ('id','slug','name_ar','name_en','price_egp','piece_count','collection_id','description_ar','materials_ar','short_description_ar')} for p in snapshot['Product'] if p['is_full_set'] and p['is_active'] and not p['is_archived']]
(OUT/'sets.json').write_text(json.dumps(sets,ensure_ascii=False,indent=2,cls=DjangoJSONEncoder),'utf8')
print('Snapshot ready:',{k:len(v) for k,v in snapshot.items()},'source',digest,flush=True)
