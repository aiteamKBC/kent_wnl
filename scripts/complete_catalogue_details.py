"""Complete source descriptions and authoritative detail-page counts.
Preserve dimensions, stock and extra products. A journal supports review/rollback.
"""
import os,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from django.db import transaction
from apps.catalog.models import Product
COLORS={
'joooz':('الألوان المتاحة: لون خشب الجوز. لون الجلد: أسود وأخضر.', 'Available colours: walnut wood. Leather colours: black and green.'),
'trust':('الألوان المتاحة: بني، سيلفر، أسود، زيتي. لون الجلد: أسود.','Available colours: brown, silver, black, olive. Leather: black.'),
'cardian':('الألوان المتاحة: بني محمر غامق، بني فاتح «خشبي»، زيتي، أسود، فضي. لون الجلد: أسود.','Available colours: dark reddish brown, light wood brown, olive, black, silver. Leather: black.'),
'leyenda':('الألوان المتاحة: أسود، لييندا بني فاتح «خشبي»، بني محمر. لون الجلد: أسود.','Available colours: black, light wood brown, reddish brown. Leather: black.'),
'lilac':('الألوان المتاحة: بني، أسود، بني غامق. لون الجلد: أسود. متاح بساعة أو بدون مع اختلاف السعر.','Available colours: brown, black, dark brown. Leather: black. Available with or without a clock at different prices.'),
'linora':('الألوان المتاحة: بني. لون الجلد: أسود.','Available colour: brown. Leather: black.'),
'velora':('الألوان المتاحة: بني. لون الجلد: أسود.','Available colour: brown. Leather: black.'),
'refinado':('الألوان المتاحة: أسود، بني. لون الجلد: أسود.','Available colours: black, brown. Leather: black.')}
INTRO={
'joooz':('طقم مكتبي من خشب الجوز يضيف لمسة راقية إلى مساحة العمل. اختيار لمن يقدّر حضور الخشب وأناقة التفاصيل، ويرغب في تنسيق أدوات مكتبه ضمن مجموعة متناسقة تعكس أسلوبه.','A walnut desk set that adds an elegant touch to the workspace, for those who appreciate the presence of wood and refined details and want coordinated desk accessories that reflect their style.'),
'refinado':('تصميم باللون الأسود يجمع بين الخطوط الهندسية والحواف المنحنية، وتكمله تفاصيل فضية ولوحة اسم أمامية بارزة. قطع متناسقة تساعد على ترتيب أدوات المكتب، وتمنح مساحة العمل طابعًا عصريًا وأناقة هادئة.','A black design combining geometric lines and curved edges, complemented by silver details and a prominent front nameplate. Coordinated pieces organise desk accessories and give the workspace a contemporary character and understated elegance.'),
'trust':('تشطيب زيتي عميق يتكامل مع الأسطح السوداء ولوحة الاسم فضية اللون، ليضيف لمسة لونية مميزة إلى المكتب ضمن مجموعة متناسقة وعملية.','A deep olive finish complements the black surfaces and silver-coloured nameplate, adding a distinctive colour to a coordinated, practical desk set.'),
'trust-black':('تصميم أسود موحّد بحواف ناعمة ولوحة اسم فضية اللون. اختيار بطابع رسمي وهادئ، يجمع أدوات المكتب في تنسيق أنيق وسهل الاستخدام.','A uniform black design with smooth edges and a silver-coloured nameplate. A formal, understated choice arranging desk accessories elegantly for easy use.'),
'silver':('تشطيب فضي يتباين مع الأسطح والقواعد السوداء، ويبرز خطوط القطع وتفاصيلها. اختيار بطابع عصري يمنح مساحة العمل مظهرًا مرتبًا ومتناسقًا.','A silver finish contrasts with black surfaces and bases, highlighting the lines and details. A contemporary choice for an orderly, coordinated workspace.'),
'trust-brown':('درجة بنية دافئة مع أسطح سوداء ولوحة اسم ذهبية اللون، تمنح المكتب طابعًا كلاسيكيًا. وتضم النسخة المصوّرة ساعة مكتبية تكمّل تفاصيل المجموعة. (بساعة كريستال) اختياري.','A warm brown shade with black surfaces and a gold-coloured nameplate gives the desk a classic character. The photographed version includes a desk clock completing the set. Crystal clock optional.'),
'cardian-bino':('درجة بنية داكنة بلمسة محمّرة، تتكامل مع الأسطح السوداء ولوحة الاسم ذات اللون الذهبي. تنسيق دافئ يمنح المكتب طابعًا كلاسيكيًا وحضورًا مميزًا.','A dark brown shade with a reddish touch complements black surfaces and a gold-coloured nameplate. A warm arrangement gives the desk a classic character and distinctive presence.'),
'quadrad':('تشطيب بني فاتح بدرجة خشبية دافئة، يتناغم مع الأسطح السوداء ولوحة الاسم ذات اللون الذهبي. اختيار يبرز انحناءات المجموعة ويضيف لمسة دافئة إلى المكتب.','A warm light wood brown finish harmonises with black surfaces and a gold-coloured nameplate, highlighting the curves and adding warmth to the desk.'),
'green':('درجة خضراء داكنة تتناغم مع الأسطح السوداء والحواف المقوّسة، لتمنح المكتب مظهرًا هادئًا ومميزًا. اختيار يضيف حضورًا للون مع الحفاظ على تناسق المجموعة.','A dark green shade harmonises with black surfaces and curved edges for an understated, distinctive desk, adding colour while preserving the coordinated design.'),
'silver-v2':('تشطيب فضي مع أسطح سوداء يبرز انحناءات القطع وتفاصيلها. تباين أنيق يمنح المجموعة طابعًا عصريًا، ويكمل مساحة العمل بتنسيق متوازن.','A silver finish with black surfaces highlights the curves and details. An elegant contrast gives the set a contemporary character and balanced arrangement.'),
'leyenda':('تشطيب بني فاتح بدرجة عسلية، يتناغم مع الأسطح السوداء والتفاصيل الذهبية. تبرز الخطوط المنحنية جمال القطع، لتمنح المكتب مظهرًا متناسقًا ولمسة دافئة.','A honey-toned light brown finish harmonises with black surfaces and gold details. Curved lines highlight the pieces, giving the desk a coordinated appearance and warm touch.'),
'leyenda-brown':('تشطيب بني محمر عميق، مع أسطح سوداء وتفاصيل ذهبية تمنح المجموعة طابعًا كلاسيكيًا. تصميم يجمع أدوات المكتب في تنسيق أنيق، ويضيف حضورًا مميزًا إلى مساحة العمل.','A deep reddish brown finish with black surfaces and gold details gives the set a classic character. An elegant arrangement of desk accessories adds a distinctive presence to the workspace.'),
'lilac-brown':('درجة بنية داكنة بلمسة محمّرة، تتكامل مع الأسطح السوداء ولوحة الاسم ذات اللون الذهبي. تنسيق دافئ يمنح المكتب طابعًا كلاسيكيًا وحضورًا مميزًا.','A dark brown shade with a reddish touch complements black surfaces and a gold-coloured nameplate. A warm arrangement gives the desk a classic character and distinctive presence.'),
'lilac-brown-clock':('تشطيب بني غامق يتناغم مع الأسطح السوداء والتفاصيل الذهبية. تضم هذه النسخة ساعة مكتبية تكمل المجموعة وتضيف لمسة عملية إلى تصميمها الكلاسيكي، لتمنح المكتب مظهرًا أنيقًا ومتكاملاً.','A dark brown finish harmonises with black surfaces and gold details. This version includes a desk clock, adding a practical touch to its classic design and giving the desk an elegant, complete appearance.')}
def family(c):
 if c in ('trust','trust-black','trust-brown','silver'):return 'trust'
 if c in ('doba','green','silver-v2','cardian-bino','quadrad'):return 'cardian'
 if c.startswith('leyenda'):return 'leyenda'
 if c.startswith('lilac'):return 'lilac'
 return c
changes=[]
for p in Product.objects.filter(is_full_set=True,is_archived=False,collection__is_archived=False).select_related('collection'):
 c=p.collection.slug;f=family(c);parts=[[],[]]
 key=c
 if c.startswith('leyenda-brown'):key='leyenda-brown'
 if key in INTRO:
  for i in (0,1):parts[i].append(INTRO[key][i])
 for i,lang in enumerate(('ar','en')):
  parts[i].append(getattr(p,'materials_'+lang) or '')
  parts[i].append(COLORS[f][i])
 if f=='leyenda':
  parts[0].append('الأقلام المعروضة متاحة حسب المخزون، ويُرجى التأكد من توافرها عند الطلب.')
  parts[1].append('Displayed pens are subject to stock availability; please confirm availability when ordering.')
 ar,en=['\n'.join(x for x in part if x) for part in parts]
 values={'description':ar,'description_ar':ar,'description_en':en}
 if f=='joooz':values['piece_count']=13
 elif f=='trust':values['piece_count']=11
 elif f in ('cardian','lilac','refinado'):values['piece_count']=12
 elif f=='linora':values['piece_count']=10
 elif f=='velora':values['piece_count']=11
 if f=='velora':values.update(name='طقم فلورا',name_ar='طقم فلورا',name_en='Filora Desk Set')
 changes.append({'id':p.pk,'slug':p.slug,'before':{k:getattr(p,k) for k in values},'after':values})
out=ROOT/'output/catalogue-full-review/detail-changes.json';out.write_text(json.dumps(changes,ensure_ascii=False,indent=2),'utf8')
with transaction.atomic():
 for row in changes:
  Product.objects.filter(pk=row['id']).rewrite(False).update(**row['after'])
print('Completed',len(changes),'set descriptions and detail-page counts.')
