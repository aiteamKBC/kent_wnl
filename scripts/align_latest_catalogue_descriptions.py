"""Use visually rechecked PDF passages for sets; never modify piece descriptions."""
import os,sys,json,ast
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/latest-catalogue-audit'
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from apps.catalog.models import Product
from django.db import transaction
from django.core.serializers.json import DjangoJSONEncoder

def literal(path,name):
 for node in ast.parse((ROOT/path).read_text('utf8')).body:
  if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in node.targets):return ast.literal_eval(node.value)
 raise KeyError(name)
# These transcriptions were checked again against all 42 pages of revision 6cec112a44b4.
specs=literal('scripts/catalogue_exact_copy.py','SPECS')
intro=literal('scripts/complete_catalogue_details.py','INTRO')
colors=literal('scripts/complete_catalogue_details.py','COLORS')
before=json.loads((OUT/'before.json').read_text('utf8'));old={p['id']:p for p in before['Product']};cs={c['id']:c for c in before['Collection']}
linora=next(p for p in before['Product'] if p['slug']=='linora-set')
specs['linora']=(28,linora['materials_ar'],linora['materials_en'])
colors_ar={
 'joooz':'الألوان المتاحة - لون خشب الجوز\nلون الجلد - أسود وأخضر',
 'trust':'الألوان المتاحة - لون بنى - سيلفر - أسود - زيتى\nلون الجلد - أسود',
 'cardian':'الألوان المتاحة - بني محمر غامق - بني فاتح «خشبي»- زيتي - أسود - فضي.\nلون الجلد - أسود',
 'leyenda':'الألوان المتاحة -أسود- لييندا بني فاتح «خشبي»- بني محمر\nلون الجلد - أسود',
 'lilac':'الألوان المتاحة - لون بنى - أسود - بنى غامق\nلون الجلد - أسود\nمتاح بساعة او بدون مع اختلاف السعر',
 'linora':'الألوان المتاحة - لون بنى\nلون الجلد - أسود',
 'velora':'الألوان المتاحة - لون بنى\nلون الجلد - أسود',
 'refinado':'الألوان المتاحة - لون اسود - بنى\nلون الجلد - أسود',
}
def family(c):
 if c in ('trust','trust-black','trust-brown','silver'):return 'trust'
 if c in ('doba','green','silver-v2','cardian-bino','quadrad'):return 'cardian'
 if c.startswith('leyenda'):return 'leyenda'
 if c.startswith('lilac'):return 'lilac'
 return c
changes=[];verified=[]
for p in before['Product']:
 if not p['is_full_set'] or not p['is_active'] or p['is_archived']:continue
 c=cs[p['collection_id']]['slug'];f=family(c);source_page,ar,en=specs[f]
 key='leyenda-brown' if c.startswith('leyenda-brown') else c
 paragraphs=[[],[]]
 if c=='trust':
  paragraphs[0].append('طقم تراست بخامة أساسية من MDF مع تفاصيل جلدية، يجمع في النسخة المصوّرة اللون الزيتي مع الأسطح السوداء ولوحة اسم فضية اللون، بقواعد مبطّنة بالجوخ الأسود لحماية سطح المكتب من الخدوش.')
  paragraphs[1].append('The Trust set uses MDF with leather details. The pictured version combines olive colouring with black surfaces and a silver-coloured nameplate, with black felt-lined bases to protect the desk from scratches.')
 if key in intro:
  for n in (0,1):paragraphs[n].append(intro[key][n])
 for n,material in enumerate((ar,en)):
  paragraphs[n].append(material)
  paragraphs[n].append(colors_ar[f] if n==0 else colors[f][1])
 if f=='leyenda':
  paragraphs[0].append('الأقلام المعروضة متاحة حسب المخزون، ويُرجى التأكد من توافرها عند الطلب.')
  paragraphs[1].append('Displayed pens are subject to stock availability; please confirm availability when ordering.')
 values={}
 for field,arabic,english in [('materials',ar,en),('short_description',ar,en),('description','\n'.join(paragraphs[0]),'\n'.join(paragraphs[1]))]:
  values.update({field:arabic,field+'_ar':arabic,field+'_en':english})
 verified.append({'slug':p['slug'],'specification_page':source_page,'configuration_page':22 if f=='leyenda' else 26 if f=='lilac' else None,'description_ar':values['description_ar'],'materials_ar':ar})
 values={k:v for k,v in values.items() if p[k]!=v}
 if values:changes.append({'id':p['id'],'slug':p['slug'],'before':{k:p[k] for k in values},'after':values})
(OUT/'description-plan.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),'utf8')
with transaction.atomic():
 for c in changes:
  p=Product.objects.rewrite(False).select_for_update().get(pk=c['id'])
  assert all(p.__dict__[k]==v for k,v in c['before'].items()),c['slug']
  Product.objects.rewrite(False).filter(pk=p.pk).update(**c['after'])
protected=['description','description_ar','description_en','short_description','short_description_ar','short_description_en','materials','materials_ar','materials_en','dimensions','dimensions_ar','dimensions_en','name','name_ar','name_en']
for p in Product.objects.filter(is_full_set=False).rewrite(False).values('id',*protected):
 assert all(p[k]==old[p['id']][k] for k in protected),p['id']
(OUT/'descriptions-verified.json').write_text(json.dumps({'sets':verified,'piece_copy_unchanged':True,'changed_sets':len(changes)},ensure_ascii=False,indent=2),'utf8')
print('Copied reviewed PDF descriptions for',len(verified),'sets. All piece names, descriptions, specifications and measurements unchanged.')
