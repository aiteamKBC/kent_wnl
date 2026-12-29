import os,sys,json,csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from apps.catalog.models import Product,CrystalProduct
plan=json.loads((OUT/'applied.json').read_text('utf8'))['changes']
extra=json.loads((OUT/'configuration-prices-applied.json').read_text('utf8'))
expected={(c['model'],c['slug']):c for c in plan}
products=list(Product.objects.rewrite(False).filter(is_active=True))
crystals=list(CrystalProduct.objects.all())
assert len(products)==221 and len(crystals)==12
for model,items in [('Product',products),('CrystalProduct',crystals)]:
 for obj in items:
  change=expected.get((model,obj.slug))
  if change:
   for field,value in change['after'].items():assert str(obj.__dict__[field])==str(value),(obj.slug,field)
for c in extra:assert str(next(p for p in products if p.slug==c['slug']).price_egp)==c['after']
def verify_api(obj):
 p=requests.get(f'http://localhost:5173/api/products/{obj.slug}/?lang=en',timeout=90).json()
 assert p['slug']==obj.slug
 if obj.show_price and obj.price_egp is not None:assert float(p['price'])==float(obj.price_egp),(obj.slug,'price')
 if obj.materials_en:assert p['materials']==obj.materials_en,(obj.slug,'materials')
 return {'slug':obj.slug,'price':p['price'],'piece_count':p.get('piece_count'),'component_total':sum(c['quantity'] for c in p.get('components',[]))}
with ThreadPoolExecutor(max_workers=4) as pool:api=list(pool.map(verify_api,products))
(OUT/'api-verification.json').write_text(json.dumps(api,ensure_ascii=False,indent=2),'utf8')
rows=[]
for model,items in [('Product',products),('CrystalProduct',crystals)]:
 for obj in items:
  c=expected.get((model,obj.slug));price=obj.price_egp if model=='Product' else obj.price
  rows.append({'slug':obj.slug,'name':obj.name_ar,'type':model,'price':price,'pieces':getattr(obj,'piece_count',''),'catalogue_pages':','.join(map(str,c['pages'])) if c else '', 'status':'مطابق وتم تحديثه' if c else 'غير مسعّر صراحة في الكاتالوج؛ لم نغيّر سعره'})
with (OUT/'product-comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
unmatched=[r for r in rows if not r['catalogue_pages']]
text='''# مراجعة كاتالوج كنت والأسعار

تمت مراجعة صفحات الكاتالوج الـ٤٢ ومطابقة ٢٢١ منتجًا فعالًا و١٢ منتج كريستال بالموقع. لم تُضف أو تُحذف منتجات أو صور، ولم تتغير المخزونات أو صلاحية الشراء.

## ما تم تنفيذه

- تحديث ٢٢٠ سجلًا موجودًا بالأسعار المؤكدة والوصف والخامات بالعربية والإنجليزية.
- إضافة أسعار ٤ نسخ لونية طبقًا لاختيار تجهيز الطقم؛ إجمالي المنتجات ذات الأسعار المحددة في هذه المراجعة ٣٩ (٣٤ منتجًا و٥ كريستال).
- لييندا: حامل أقلام ١٤٬٥٠٠، لوحة اسم ١٦٬٠٠٠، ستاند كريستال ١٦٬٥٠٠ جنيه. تغيير التجهيز يختار منتجًا موجودًا ويحدّث صورته وسعره ومحتوياته. يحتفظ باللون إن كان متاحًا؛ اللون البديل مكتوب على الاختيار إن لم يتوفر نفس اللون.
- ليلك: بدون ساعة ١١٬٥٠٠، بساعة ١٢٬٠٠٠ جنيه. الألوان تعرض النسخ المتاحة من نفس التجهيز.
- أسعار الأطقم الأخرى: تراست ٩٬٠٠٠، تراست البني ١٠٬٠٠٠، دوبا/كارديان ٨٬٠٠٠، فيلورا ١٣٬٥٠٠، ريفينادو ١١٬٥٠٠ جنيه.
- أسعار القطع المنفردة المصرّح بها فقط: لوحة الاسم اليدوية ٢٬٥٠٠؛ لوحات كارديان ولييندا ١٬٠٠٠؛ علبة مناديل كارديان ٩٠٠؛ حامل التقويم ٥٥٠. باقي قطع الأطقم ليس لها سعر منفرد مؤكد، ولم تُخمن أسعارها.

## الموجود بالكاتالوج وغير الموجود بالموقع

- مجموعة خشب الجوز Walnut، ومجموعة لينورا Linora، بما فيهما القطع المعروضة التابعة لهما.
- اللون البني لطقم ريفينادو مذكور بالكاتالوج؛ الموجود بالموقع أسود.
- لم تُضف هذه المنتجات تنفيذًا لطلبك.

## الموجود بالموقع وغير المسعّر صراحة في الكاتالوج

- صندوق تقديم مارون.
- سبعة موديلات/نسخ كريستال إضافية؛ أسماؤها في القائمة التالية. لم نعمم سعر موديل مختلف عليها.
- أشكال وألوان إضافية لنفس العائلات، ومنها لوحة لييندا المستطيلة والنسخ السوداء مع الساعة/الكريستال. ربطنا أسعار التجهيزات المعتمدة بها طبقًا لطلبك، مع الحفاظ على صورها.
- قطع المجموعات الموجودة منفردة بالموقع تُعرض في الكاتالوج ضمن الأطقم غالبًا، وليس كمنتجات منفردة مسعّرة؛ هذا لا يعني أنها منتجات زائدة غير مطابقة.

## اختلافات الأعداد التي ما زالت تحتاج حسمًا

- لييندا الأساسي: صفحة الأسعار ٢٢ تقول ١٣ قطعة؛ الموقع ومجموع مكوناته ١٢. لم تُخترع قطعة إضافية.
- لييندا الأسود بالكريستال: صفحة الأسعار تقول ١٤؛ الموقع ومجموع مكوناته ١٣. البني بالكريستال ١٤ بالفعل.
- صفحة مواصفات لييندا ١٩ تقول ١٢، بينما صفحة أسعارها ٢٢ تقول ١٣/١٤ حسب التجهيز.
- تراست: فهرس الكاتالوج يقول ١٢ والمواصفات تقول ١١؛ الموقع يعرض ١١ للنسخ الأساسية و١٢ للبني المزود بالساعة.
- Walnut: الفهرس يقول ١١ والمواصفات ١٣؛ غير موجود بالموقع فلم يُضف.

بقيت أعداد ومكونات الموقع متطابقة داخليًا، دون تغيير تخميني. المقاسات التي لا يذكرها الكاتالوج لم تُعدل.

## الملفات والأدلة

- product-comparison.csv: جميع المنتجات الحالية، أسعارها، مصدر المطابقة، وأعداد القطع.
- applied.json: القيم قبل وبعد لكل تحديث، مع صفحات المصدر.
- configuration-prices-applied.json: أسعار النسخ اللونية الأربع.
- api-verification.json: قراءة مستقلة لكل المنتجات الـ٢٢١ من واجهة الموقع للتحقق من الأسعار والخامات.
- browser-verification.json وصور المتصفح: تجربة اختيار التجهيزات على الديسكتوب والموبايل.

### سجلات بدون تحديث نصّي مباشر من الكاتالوج

'''
for r in unmatched:text+=f"- {r['name']} (`{r['slug']}`)\n"
(OUT/'report-ar.md').write_text(text,'utf8')
print('Verified all',len(api),'product API responses; report and 233-row comparison written.')
