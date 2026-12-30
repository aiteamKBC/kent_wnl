import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
def read(name): return json.loads((OUT / name).read_text('utf8'))
products = read('Product-before.json')
collections = {r['pk']: r['fields']['slug'] for r in read('Collection-before.json')}
plan = []

# Transcribed specification facts, checked against the rendered pages.
specs = {
 'trust': (9, 'خشب صناعي MDF بسمك 1 سم وحواف مستديرة. جلد طبيعي في الأجزاء المكسوّة، ونحاس في التفاصيل المعدنية، وقواعد مبطنة بالجوخ الأسود لحماية سطح المكتب.', '1 cm MDF with rounded edges. Natural leather on upholstered areas, brass metal details and black felt underneath to protect the desk.'),
 'cardian': (14, 'خشب صناعي MDF بسمك 8 مم. جلد سكاي ممتاز في الأجزاء المكسوّة، واستانلس في الأجزاء المعدنية، وقواعد مبطنة بالجوخ الأسود لحماية سطح المكتب.', '8 mm MDF. Premium Sky synthetic leather on upholstered areas, stainless-steel metal parts and black felt underneath to protect the desk.'),
 'leyenda': (19, 'خشب الزان الروماني. جلد سكاي ممتاز في الأجزاء المكسوّة، واستانلس في التفاصيل المعدنية، وتبطين سفلي من الجوخ الأسود لحماية سطح المكتب.', 'Romanian beech wood. Premium Sky synthetic leather on upholstered areas, stainless-steel metal details and black felt underneath to protect the desk.'),
 'lilac': (24, 'خشب ليلك هندي بتشطيب أنيق. جلد سكاي ممتاز في الأجزاء المكسوّة، ونحاس في التفاصيل المعدنية، وتبطين سفلي من الجوخ الأسود لحماية سطح المكتب.', 'Indian lilac wood with a refined finish. Premium Sky synthetic leather on upholstered areas, brass metal details and black felt underneath to protect the desk.'),
 'velora': (31, 'خشب الزان الروماني بتشطيب بني دافئ وحواف ناعمة. جلد طبيعي في الأجزاء المكسوّة، ونحاس في التفاصيل المعدنية، وتبطين سفلي من الجوخ الأسود لحماية سطح المكتب.', 'Romanian beech wood with a warm brown finish and smooth edges. Natural leather on upholstered areas, brass metal details and black felt underneath to protect the desk.'),
 'refinado': (34, 'خشب الزان الروماني.', 'Romanian beech wood.'),
}
def family(c):
 if c in ['trust','trust-black','trust-brown','silver']: return 'trust'
 if c in ['doba','cardian-bino','quadrad','green','silver-v2']: return 'cardian'
 if c.startswith('leyenda'): return 'leyenda'
 if c.startswith('lilac'): return 'lilac'
 return c if c in specs else None

prices = {
 'velora-set': (13500,31),
 'trust-set': (9000,11), 'trust-black-set': (9000,11), 'silver-set': (9000,12),
 'trust-brown-set': (10000,12),
 'doba-set': (8000,14), 'cardian-bino-set': (8000,16), 'quadrad-set': (8000,16),
 'green-set': (8000,17), 'silver-v2-set': (8000,17),
 'lilac-set': (11500,24), 'lilac-brown-set': (11500,26), 'lilac-brown-clock-set': (12000,26),
 'refinado-set': (11500,34),
 'leyenda-brown-set': (14500,22), 'leyenda-brown-oval-set': (16000,22),
 'leyenda-brown-nameplate-set': (16000,22), 'leyenda-brown-crystal-set': (16500,22),
 'handmade-gold-nameplate': (2500,37), 'handmade-brown-nameplate': (2500,37),
 'doba-nameplate': (1000,37), 'cardian-bino-nameplate': (1000,37), 'quadrad-nameplate': (1000,37),
 'leyenda-oval-nameplate': (1000,37), 'leyenda-black-nameplate': (1000,37),
 'doba-tissue-box': (900,38), 'cardian-bino-tissue-box': (900,38), 'quadrad-tissue-box': (900,38),
 'doba-note-holder': (550,38), 'cardian-bino-note-holder': (550,38),
}
standalone = {
 'handmade-gold-nameplate': ('حامل اسم هاند ميد فاخر باللون الذهبي، بطابع كلاسيكي ولمسات تشطيب مميزة.', 'A luxury handmade gold nameplate holder with classic styling and distinctive finishing.'),
 'handmade-brown-nameplate': ('حامل اسم هاند ميد فاخر باللون البني، بطابع كلاسيكي ولمسات تشطيب مميزة.', 'A luxury handmade brown nameplate holder with classic styling and distinctive finishing.'),
}
for slug in ['doba-tissue-box','cardian-bino-tissue-box','quadrad-tissue-box']:
 standalone[slug] = ('حافظة مناديل مزوّدة بمساحة داخلية إضافية لتنظيم وحفظ المقتنيات الصغيرة مثل المفاتيح والساعات، مع إمكانية استخدام الوظيفتين في نفس الوقت.', 'A tissue box with additional internal storage for small belongings such as keys and watches. Both functions can be used at the same time.')
for slug in ['doba-note-holder','cardian-bino-note-holder']:
 standalone[slug] = ('حامل نتيجة بسطح مائل وحلقتين معدنيتين لتثبيت صفحات النتيجة المكتبية وتنظيمها بشكل واضح وسهل الاستخدام.', 'A desk calendar holder with a sloping surface and two metal rings to hold and organise calendar pages for easy use.')

for row in products:
 f=row['fields']; slug=f['slug']; fam=family(collections[f['collection']]); values={}; pages=[]
 if fam:
  page, ar, en=specs[fam];pages.append(page)
  if f['is_full_set']:
   values.update(materials_ar=ar,materials_en=en)
   intro_ar=f['name_ar'] + ' — ' + ar
   intro_en=f['name_en'] + '. ' + en
   if fam=='velora':
    intro_ar='طقم فلورا (فيلورا) لتنسيق أدوات المكتب، بتشطيب بني دافئ وحواف ناعمة. '+ar
    intro_en='Filora (Velora) desk set with a warm brown finish and smooth edges. '+en
   if fam=='cardian':
    intro_ar=f['name_ar']+' من مجموعة كارديان لتنسيق أدوات المكتب وتنظيم مساحة العمل. '+ar
    intro_en=f['name_en']+' from the Cardian collection, for organising desk accessories and the workspace. '+en
   if fam=='refinado':
    intro_ar='طقم ريفينادو من خشب الزان الروماني باللون الأسود، يجمع بين الخطوط الهندسية والحواف المنحنية والتفاصيل الفضية ولوحة اسم أمامية بارزة. قطع متناسقة لترتيب أدوات المكتب.'
    intro_en='A black Romanian-beech Refinado desk set combining geometric lines, curved edges, silver details and a prominent front nameplate. Coordinated pieces for organising desk accessories.'
   values.update(short_description_ar=intro_ar,short_description_en=intro_en,description_ar=intro_ar,description_en=intro_en)
   if fam=='leyenda':
    values['description_ar']+=' الأقلام المعروضة متاحة حسب المخزون؛ يُرجى التأكد من توافرها عند الطلب.'
    values['description_en']+=' Displayed pens are subject to stock availability; please confirm availability when ordering.'
  elif not any(x in slug for x in ['-pens','crystal-stand','desk-clock']):
   # These are collection-level facts, not a claim that each piece contains every material.
   values['materials_ar']='خامات المجموعة كما وردت في الكاتالوج: '+ar
   values['materials_en']='Collection materials as specified in the catalogue: '+en
   base_ar=f.get('short_description_ar') or f['name_ar']
   base_en=f.get('short_description_en') or f['name_en']
   values['description_ar']=base_ar+'\n\n'+values['materials_ar']
   values['description_en']=base_en+'\n\n'+values['materials_en']
 if slug in prices:
  price,page=prices[slug];pages.append(page)
  values.update(price_egp=f'{price:.2f}',show_price=True)
 if slug in standalone:
  ar,en=standalone[slug];values.update(short_description_ar=ar,short_description_en=en,description_ar=ar,description_en=en)
 if values:
  # Mirror translated Arabic to legacy base columns used by admin/fallback consumers.
  for key,value in list(values.items()):
   if key.endswith('_ar'): values[key[:-3]]=value
  values={k:v for k,v in values.items() if f.get(k)!=v}
  if values: plan.append({'model':'Product','pk':row['pk'],'slug':slug,'pages':sorted(set(pages)), 'before':{k:f.get(k) for k in values},'after':values})

crystal_prices = {
 'gold-crystal-watch':(1500,41,'دياموند','Diamond','ساعة كريستال مكتبية مستقلة بإطار ذهبي.','A standalone crystal desk clock with a gold bezel.'),
 'gold-watch-cards-thin-pen':(2400,41,'بيزنس كارد كريستال','Business Card Crystal Set','حامل كروت وساعة وحاملان للأقلام.','A card holder, clock and two pen holders.'),
 'silver-watch-black-base-2pens':(2400,40,'أرجنت','Argent','حامل اسم وساعة وحاملان للأقلام، بقاعدة سوداء وأقلام فضية.','A nameplate holder, clock and two pen holders on a black base with silver pens.'),
 'gold-watch-cards-pen':(1800,40,'مقلمة كريستال بساعة','Crystal Desk Organizer','ساعة وحامل كروت ومقلمة كريستال.','A crystal clock, card holder and pen cup.'),
 'gold-watch-black-pen':(2000,40,'بينور','Pennor','ساعة كريستال مع حامل قلم، بقاعدة شفافة وتفاصيل ذهبية وقلم أسود وذهبي.','A crystal clock with a pen holder on a clear base, with gold details and a black-and-gold pen.'),
}
for row in read('CrystalProduct-before.json'):
 f=row['fields'];slug=f['slug']
 if slug not in crystal_prices: continue
 price,page,ar,en,da,de=crystal_prices[slug]
 values={'price':f'{price:.2f}','show_price':True,'name_ar':ar,'name_en':en,'description_ar':da+' الأقلام والألوان حسب التوافر وقت الطلب.','description_en':de+' Pens and colours are subject to availability when ordering.'}
 values={k:v for k,v in values.items() if f.get(k)!=v}
 plan.append({'model':'CrystalProduct','pk':row['pk'],'slug':slug,'pages':[page],'before':{k:f.get(k) for k in values},'after':values})

(OUT/'change-plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),'utf8')
print('Planned rows:',len(plan),'priced products:',len(prices),'priced crystals:',len(crystal_prices))
print('No creates, deletes, stock, availability, image, URL or purchasing-mode changes.')
