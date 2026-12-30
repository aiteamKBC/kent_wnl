"""Copy verified catalogue facts, with a before/after journal and concurrent-edit checks.

Run without arguments to prepare the plan; --apply commits that reviewed plan.
Source: user supplied 42-page Premium Portrait Catalogue, visually checked 2026-12-29.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/catalogue-exact-audit'
sys.path.insert(0, str(ROOT / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
import django
django.setup()
from django.db import transaction
from django.core.serializers.json import DjangoJSONEncoder
from django.utils import timezone
from apps.catalog.models import Product, Collection, SetComponent

SPECS = {
 'trust': (9, 'الخشب: خشب صناعي MDF بتشطيب متناسق وحواف مستديرة. سمك 1 سم.\nالجلد: جلد طبيعي في الأجزاء المكسوّة.\nالمعدن: نحاس في الأجزاء والتفاصيل المعدنية.\nالتبطين السفلي: جوخ أسود لحماية سطح المكتب من الخدوش.', 'Wood: MDF with a coordinated finish and rounded edges, 1 cm thick.\nLeather: natural leather on upholstered areas.\nMetal: brass in metal parts and details.\nUnderside lining: black felt to protect the desk from scratches.'),
 'cardian': (14, 'طقم مكتبي من خشب MDF لتنسيق أدوات المكتب وتنظيم مساحة العمل. سمك 8 مللي.\nالجلد: جلد سكاى ممتاز في الأجزاء المكسوّة.\nالمعدن: استانلس في الأجزاء المعدنية.\nالتبطين السفلي: قواعد مبطّنة بالجوخ الأسود لحماية سطح المكتب من الخدوش.', 'MDF desk set for arranging desk accessories and organising the workspace, 8 mm thick.\nLeather: premium Sky leather on upholstered areas.\nMetal: stainless steel in metal parts.\nUnderside lining: bases lined with black felt to protect the desk from scratches.'),
 'leyenda': (19, 'الخشب: خشب الزان الروماني.\nالجلد: جلد سكاى ممتاز في الأجزاء المكسوّة.\nالمعدن: استانلس في الأجزاء والتفاصيل المعدنية.\nالتبطين السفلي: جوخ أسود لحماية سطح المكتب من الخدوش.', 'Wood: Romanian beech.\nLeather: premium Sky leather on upholstered areas.\nMetal: stainless steel in metal parts and details.\nUnderside lining: black felt to protect the desk from scratches.'),
 'lilac': (24, 'الخشب: خشب ليلك هندى بتشطيب أنيق.\nالجلد: جلد سكاى ممتاز في الأجزاء المكسوّة.\nالمعدن: نحاس في الأجزاء والتفاصيل المعدنية.\nالتبطين السفلي: جوخ أسود لحماية سطح المكتب من الخدوش.', 'Wood: Indian lilac with an elegant finish.\nLeather: premium Sky leather on upholstered areas.\nMetal: brass in metal parts and details.\nUnderside lining: black felt to protect the desk from scratches.'),
 'velora': (31, 'الخشب: خشب الزان الروماني بتشطيب بني دافئ وحواف ناعمة.\nالجلد: جلد طبيعي في الأجزاء المكسوّة.\nالمعدن: نحاس في الأجزاء والتفاصيل المعدنية.\nالتبطين السفلي: جوخ أسود لحماية سطح المكتب من الخدوش.', 'Wood: Romanian beech with a warm brown finish and smooth edges.\nLeather: natural leather on upholstered areas.\nMetal: brass in metal parts and details.\nUnderside lining: black felt to protect the desk from scratches.'),
 'refinado': (34, 'الخامة الأساسية: خشب الزان الروماني.', 'Main material: Romanian beech wood.'),
 'joooz': (6, 'الخشب: خشب الجوز الطبيعي.\nالتشطيب: بني طبيعي داكن بعروق خشبية واضحة وحواف مستديرة.\nالجلد: جلد سكاى ممتاز في الأجزاء المكسوّة.\nالمعدن: استانلس في التفاصيل المعدنية الظاهرة.\nالتبطين السفلي: جوخ أخضر لحماية سطح المكتب من الخدوش.', 'Wood: natural walnut.\nFinish: dark natural brown with visible wood grain and rounded edges.\nLeather: premium Sky leather on upholstered areas.\nMetal: stainless steel in visible metal details.\nUnderside lining: green felt to protect the desk from scratches.'),
}

def family(slug):
 if slug in ('trust', 'trust-black', 'trust-brown', 'silver'): return 'trust'
 if slug in ('doba', 'green', 'silver-v2', 'cardian-bino', 'quadrad'): return 'cardian'
 if slug.startswith('leyenda'): return 'leyenda'
 if slug.startswith('lilac'): return 'lilac'
 return slug if slug in SPECS else None

def translated(field, ar, en):
 return {field: ar, field+'_ar': ar, field+'_en': en}

def normal(value):
 return json.loads(json.dumps(value, cls=DjangoJSONEncoder, ensure_ascii=False))

def prepare():
 baseline = json.loads((OUT/'before.json').read_text('utf8'))
 collections = {c['id']: c for c in baseline['Collection']}
 changes = []
 for p in baseline['Product']:
  fam = family(collections[p['collection_id']]['slug'])
  if not fam: continue
  page, ar, en = SPECS[fam]
  values = {}
  for field in ('care', 'seo_title', 'seo_description'):
   values.update(translated(field, '', ''))
  if p['is_full_set']:
   values.update(translated('materials', ar, en))
   description_ar, description_en = ar, en
   if fam == 'leyenda':
    description_ar += '\nالأقلام المعروضة متاحة حسب المخزون، ويُرجى التأكد من توافرها عند الطلب.'
    description_en += '\nDisplayed pens are subject to stock availability; please confirm availability when ordering.'
   values.update(translated('short_description', ar, en))
   values.update(translated('description', description_ar, description_en))
   if fam == 'joooz': values.update(price_egp='26000.00', show_price=True)
  else:
   # The PDF specifies materials for the whole set, not for every individual piece.
   # Remove inherited claims rather than asserting that each piece uses every material.
   values.update(translated('materials', '', ''))
   for field in ('short_description', 'description', 'subtitle'):
    values.update(translated(field, '', ''))
   if p['slug'] in ('doba-tissue-box','cardian-bino-tissue-box','quadrad-tissue-box'):
    ar='حافظة مناديل مزوّدة بمساحة داخلية إضافية لتنظيم وحفظ المقتنيات الصغيرة، مثل المفاتيح والساعات، مع إمكانية استخدام الوظيفتين في نفس الوقت.'
    en='A tissue box with additional internal space for organising and storing small belongings, such as keys and watches, with both functions usable at the same time.'
    page=38
    for field in ('description','short_description'): values.update(translated(field, ar, en))
   if p['slug'] in ('doba-note-holder','cardian-bino-note-holder'):
    ar='تصميم بسطح مائل وحلقتين معدنيتين، يساعد على تثبيت صفحات النتيجة المكتبية وتنظيمها بشكل واضح وسهل الاستخدام.'
    en='A design with a sloping surface and two metal rings to hold and organise desk calendar pages clearly and conveniently.'
    page=38
    for field in ('description','short_description'): values.update(translated(field, ar, en))
  values={k:v for k,v in values.items() if p[k]!=v}
  if values: changes.append({'model':'Product','id':p['id'],'slug':p['slug'],'pages':[page], 'before':{k:p[k] for k in values},'after':values})
 for c in baseline['Collection']:
  fam=family(c['slug'])
  if not fam: continue
  page,ar,en=SPECS[fam]
  values={**translated('story',ar,en),**translated('descriptor','',''),**translated('seo_title','',''),**translated('seo_description','','')}
  values={k:v for k,v in values.items() if c[k]!=v}
  if values: changes.append({'model':'Collection','id':c['id'],'slug':c['slug'],'pages':[page], 'before':{k:c[k] for k in values},'after':values})
 # Page 22 shows the envelope holder in all three configurations. Both pieces
 # already exist; these are missing relations, not invented products or quantities.
 links=[]
 by_slug={p['slug']:p for p in baseline['Product']}
 for set_slug,piece_slug,count in [('leyenda-brown-set','leyenda-brown-letter-holder',13),('leyenda-black-crystal-set','leyenda-black-letter-holder',14)]:
  p,piece=by_slug[set_slug],by_slug[piece_slug]
  assert not any(c['set_id']==p['id'] and c['piece_id']==piece['id'] for c in baseline['SetComponent'])
  links.append({'set_id':p['id'],'piece_id':piece['id'],'finish_id':piece['default_finish_id'],'quantity':1,'order':130})
  values={'piece_count':count,**translated('subtitle',f'{count} قطعة',f'{count} pieces')}
  changes.append({'model':'Product','id':p['id'],'slug':set_slug,'pages':[22],'before':{k:p[k] for k in values},'after':values})
 plan={'changes':changes,'component_links':links}
 (OUT/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),'utf8')
 print('Prepared',len(changes),'updates and',len(links),'existing-piece links')

def apply():
 plan=json.loads((OUT/'plan.json').read_text('utf8'))
 models={'Product':Product,'Collection':Collection}
 with transaction.atomic():
  for c in plan['changes']:
   qs=models[c['model']].objects.rewrite(False)
   obj=qs.select_for_update().get(pk=c['id'],slug=c['slug'])
   for k,v in c['before'].items(): assert normal(obj.__dict__[k])==v,(c['slug'],k,'concurrent change')
   qs.filter(pk=obj.pk).update(**c['after'],updated_at=timezone.now())
  for link in plan['component_links']:
   assert not SetComponent.objects.filter(set_id=link['set_id'],piece_id=link['piece_id']).exists()
   SetComponent.objects.create(**link)
  for c in plan['changes']:
   obj=models[c['model']].objects.rewrite(False).get(pk=c['id'])
   for k,v in c['after'].items():assert normal(obj.__dict__[k])==v,(c['slug'],k)
  for link in plan['component_links']:
   p=Product.objects.get(pk=link['set_id']);assert p.piece_count==p.component_piece_total
 (OUT/'applied.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),'utf8')
 print('Applied and verified',len(plan['changes']),'updates')

if __name__ == '__main__':
 apply() if '--apply' in sys.argv else prepare()
