"""Align catalogue headings without changing links, piece copy, or visibility."""
import os,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/latest-catalogue-audit'
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from apps.catalog.models import Product,Collection
from django.db import transaction
before=json.loads((OUT/'before.json').read_text('utf8'))
names={
 'linora-set':('طقم لينورا','Linora Desk Set',28),
 'velora-set':('طقم فلورا','Filora Desk Set',31),
 'doba-set':('طقم كارديان','Cardian Desk Set',14),
 'green-set':('كارديان زيتي','Cardian Olive',17),
 'silver-v2-set':('كارديان سيلفر','Cardian Silver',17),
 'cardian-bino-set':('كارديان بني محمر غامق- بينو','Cardian Dark Reddish Brown – Bino',16),
 'quadrad-set':('كارديان بني فاتح خشبى «كوادراد»','Cardian Light Wood Brown – Quadrad',16),
 'trust-set':('تراست زيتي','Trust Olive',11),
 'trust-black-set':('تراست أسود','Trust Black',11),
 'silver-set':('تراست فضي','Trust Silver',12),
 'trust-brown-set':('تراست بني محمر','Trust Reddish Brown',12),
 'refinado-set':('طقم ريفينادو','Refinado Desk Set',34),
}
collection_names={
 'velora':('فلورا','Filora'), 'doba':('كارديان','Cardian'),
 'green':('كارديان زيتي','Cardian Olive'), 'silver-v2':('كارديان سيلفر','Cardian Silver'),
 'cardian-bino':('كارديان بني محمر غامق- بينو','Cardian Dark Reddish Brown – Bino'),
 'quadrad':('كارديان بني فاتح خشبى «كوادراد»','Cardian Light Wood Brown – Quadrad'),
 'silver':('تراست فضي','Trust Silver'),'trust-brown':('تراست بني محمر','Trust Reddish Brown'),
}
changes=[]
for p in before['Product']:
 if p['slug'] in names:
  ar,en,page=names[p['slug']]
  values={'name':ar,'name_ar':ar,'name_en':en,'card_title':en.replace(' Desk Set','')}
  values={k:v for k,v in values.items() if p[k]!=v}
  if values:changes.append({'model':'Product','id':p['id'],'slug':p['slug'],'page':page,'before':{k:p[k] for k in values},'after':values})
for c in before['Collection']:
 if c['slug'] in collection_names:
  ar,en=collection_names[c['slug']];values={'name':ar,'name_ar':ar,'name_en':en}
  values={k:v for k,v in values.items() if c[k]!=v}
  if values:changes.append({'model':'Collection','id':c['id'],'slug':c['slug'],'before':{k:c[k] for k in values},'after':values})
(OUT/'name-plan.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),'utf8')
with transaction.atomic():
 for c in changes:
  model={'Product':Product,'Collection':Collection}[c['model']]
  row=model.objects.rewrite(False).select_for_update().get(pk=c['id'])
  assert all(row.__dict__[k]==v for k,v in c['before'].items()),c['slug']
  model.objects.rewrite(False).filter(pk=c['id']).update(**c['after'])
(OUT/'names-applied.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),'utf8')
print('Aligned',len(changes),'product/collection headings; slugs, images and descriptions unchanged.')
