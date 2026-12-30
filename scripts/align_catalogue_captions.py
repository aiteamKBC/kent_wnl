"""Copy source captions; user explicitly chose literal captions over pictured function.

No sizes, prices, availability, images or archive flags are changed.
"""
import json, os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django; django.setup()
from django.db import transaction
from apps.catalog.models import Product

COMMON={'desk-pad':('سومانة المكتب','Desk pad'),'nameplate':('حامل لوحة الاسم','Nameplate holder'),'document-tray':('منظّم المستندات','Document organiser'),'tissue-box':('حافظة المناديل','Tissue holder'),'pen-holder':('مقلمة مكتبية','Pen cup'),'phone-stand':('حامل الهاتف','Phone holder'),'memo-holder':('حامل أوراق الملاحظات','Memo paper holder'),'letter-holder':('حامل الأظرف','Envelope holder'),'coaster-set':('قواعد أكواب مع حامل','Coasters with holder'),'letter-opener':('سكين فتح الأظرف','Letter opener'),'note-holder':('حامل التقويم المكتبي','Desk calendar holder')}
groups={'trust':(10,['trust','trust-black','trust-brown','silver']), 'cardian':(15,['doba','green','silver-v2','cardian-bino','quadrad']), 'leyenda':(20,['leyenda','leyenda-black','leyenda-brown']), 'lilac':(25,['lilac','lilac-brown']), 'linora':(29,['linora']), 'velora':(32,['velora']), 'refinado':(35,['refinado']), 'joooz':(7,['joooz'])}
plan=[]
def add(p,ar,en,page):
 values={'name':ar,'name_ar':ar,'name_en':en}
 before={k:getattr(p,k) for k in values}
 if before!=values:plan.append({'id':p.pk,'slug':p.slug,'source_page':page,'before':before,'after':values})
for family,(page,prefixes) in groups.items():
 for prefix in prefixes:
  mapping=dict(COMMON)
  if family=='trust':mapping['stamp-box']=('سكين فتح الأظرف','Letter opener') # literal PDF p10, per user
  if family=='cardian':
   mapping.update({'stamp-box':('منظم كروت','Card organiser'),'card-box':('منظم كروت','Card organiser'),'note-holder':('حامل النتيجة/التقويم','Calendar holder'),'memo-holder':('منظم للاوراق الصغيرة','Small paper organiser'),'letter-holder':('حامل اظرف','Envelope holder')})
   if prefix=='quadrad':mapping.update({'document-tray':mapping['note-holder'],'double-tray':COMMON['document-tray']})
  if family=='leyenda':mapping.update({'oval-nameplate':COMMON['nameplate'],'memo-holder':COMMON['coaster-set'],'note-holder':COMMON['memo-holder'],'stamp-box':('منظم الكروت','Card organiser'),'pen-stand':('حامل أقلام ثنائي مع قلمين','Dual pen holder with two pens')})
  if family=='lilac':mapping.update({'card-box':('منظم للاوراق الصغيرة','Small paper organiser'),'stamp-box':('منظم كروت','Card organiser'),'pen-stand':('حامل الأظرف مع قلم','Envelope holder with pen')})
  if family=='linora':mapping['letter-holder']=('حامل الأظرف مع قلم','Envelope holder with pen')
  if family=='velora':mapping['card-box']=('حامل التقويم المكتبي','Desk calendar holder') # literal PDF p32, per user
  if family=='refinado':mapping.update({'nameplate':('حامل لوحة الاسم مع قلمين','Nameplate holder with two pens'),'desk-organizer':COMMON['note-holder'],'card-holder':COMMON['letter-holder'],'pen-stand':('منظم الكروت مع قلم','Card organiser with pen'),'memo-holder':('منظم الأوراق الصغيره','Small paper organiser')})
  if family=='joooz':
   mapping.update({'pen-holder':('حامل الأظرف مع قلمين','Envelope holder with two pens'),'card-holder':COMMON['pen-holder'],'clock':('ساعة مكتبية خشبية','Wooden desk clock')})
   mapping.pop('letter-holder') # duplicate photo: preserve for user's extras decision
  for suffix,(ar,en) in mapping.items():
   p=Product.objects.filter(slug=prefix+'-'+suffix,is_archived=False).first()
   if p:add(p,ar,en,page)

out=ROOT/'output/catalogue-full-review/caption-changes.json'
out.write_text(json.dumps(plan,ensure_ascii=False,indent=2),'utf8')
if '--apply' in sys.argv:
 with transaction.atomic():
  for row in plan:
   p=Product.objects.select_for_update().get(pk=row['id'])
   assert all(getattr(p,k)==v for k,v in row['before'].items()),row['slug']
   Product.objects.filter(pk=p.pk).rewrite(False).update(**row['after'])
 print('Applied',len(plan),'literal source captions; dimensions and extras preserved.')
else:print('Prepared',len(plan),'caption changes.')
