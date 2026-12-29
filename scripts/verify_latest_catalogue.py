"""Read-only final revision verification and a reviewable extras report."""
import os, sys, json, hashlib, html, ast
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'output/latest-catalogue-audit'
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from apps.catalog.models import Product,Collection,CrystalProduct
from apps.core.models import CataloguePage
from django.core.serializers.json import DjangoJSONEncoder
from django.core.files.storage import default_storage
before=json.loads((OUT/'before.json').read_text('utf8'))
old={p['id']:p for p in before['Product']}
products=list(Product.all_objects.rewrite(False).values(*[f.attname for f in Product._meta.fields]))
cs={c['id']:c for c in Collection.objects.values()}
active=[p for p in products if p['is_active'] and not p['is_archived'] and cs[p['collection_id']]['is_active'] and not cs[p['collection_id']]['is_archived']]
by_slug={p['slug']:p for p in active}
protected=['name','name_ar','name_en','description','description_ar','description_en','short_description','short_description_ar','short_description_en','materials','materials_ar','materials_en','dimensions','dimensions_ar','dimensions_en']
for p in products:
 assert p['is_active']==old[p['id']]['is_active'] and p['is_archived']==old[p['id']]['is_archived'],p['slug']
 if not p['is_full_set']:assert all(p[k]==old[p['id']][k] for k in protected),p['slug']
expected=json.loads((OUT/'price-plan.json').read_text('utf8'))['expected']
assert set(expected)=={p['slug'] for p in active if p['is_full_set']}
def check(slug):
 r=requests.get('http://localhost:5173/api/products/'+slug+'/?lang=ar&inline_color=1',timeout=120);r.raise_for_status();d=r.json();e=expected[slug];p=by_slug[slug]
 assert float(d['price'])==e['price'] and d['piece_count']==e['count'],slug
 assert d['description']==p['description_ar'] and d['materials']==p['materials_ar'],slug
 return {'slug':slug,'name':d['name'],'price':e['price'],'piece_count':e['count'],'page':e['page'],'components':[{'slug':c['slug'],'name':c['name'],'quantity':c['quantity']} for c in d['components']]}
with ThreadPoolExecutor(max_workers=3) as pool:verified=list(pool.map(check,expected))
print('Verified 24 set API prices/counts/descriptions.',flush=True)
# Reuse only literal price dictionaries, never execute the older mutation script.
tree=ast.parse((ROOT/'scripts/final_catalogue_review.py').read_text('utf8'))
literals={}
for node in tree.body:
 if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('catalogue_crystals','standalone_prices'):literals[node.targets[0].id]=ast.literal_eval(node.value)
crystals=list(CrystalProduct.objects.values());crystalmap={c['slug']:c for c in crystals}
for slug,price in literals['catalogue_crystals'].items():assert float(crystalmap[slug]['price'])==price,slug
def check_piece(item):
 slug,price=item;r=requests.get('http://localhost:5173/api/products/'+slug+'/?lang=ar&inline_color=1',timeout=120);r.raise_for_status();d=r.json()
 assert float(d['price'])==price and d['description']==by_slug[slug]['description_ar'],slug
 return slug
with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(check_piece,literals['standalone_prices'].items()))
manifest=json.loads((ROOT/'output/book-reference/book/manifest.json').read_text('utf8'))
pages=list(CataloguePage.objects.filter(is_visible=True).order_by('order','id'))
assert len(pages)==len(manifest['pages'])==42
def check_page(pair):
 p,m=pair;assert str(p.image).endswith(m['file']) and 'pdf-'+manifest['source_sha256'][:12] in str(p.image)
 r=requests.get(default_storage.url(str(p.image)),timeout=120);r.raise_for_status();assert hashlib.sha256(r.content).hexdigest()==m['sha256'],m['number']
 return m['number']
with ThreadPoolExecutor(max_workers=6) as pool:verified_pages=list(pool.map(check_page,zip(pages,manifest['pages'])))
print('Verified all 42 live catalogue page hashes and standalone prices.',flush=True)
images={r['slug']:r for r in json.loads((OUT/'images.json').read_text('utf8'))}
extras=[
 {'slug':'marron-serving-box','note':'علبة تقديم الحلوى مارون: غير موجودة في صفحات الكتالوج.'},
 {'slug':'leyenda-brown-nameplate-set','note':'تجهيز لييندا بلوحة اسم مستطيلة؛ صورة تجهيز لوحة الاسم بصفحة ٢٢ تعرض الشكل البيضاوي. السعر العام للوحة الاسم موجود، لكن هذا الشكل ليس مصورًا هناك.'},
 {'slug':'leyenda-brown-nameplate','note':'لوحة الاسم المستطيلة التابعة للتجهيز السابق. القرار يشملها مع الطقم.'},
 {'slug':'trust-brown-letter-opener','note':'سكين مستقل إضافي ضمن قائمة تراست البني، بجانب العلبة المسماة «سكين فتح الأظرف» حرفيًا في صفحة ١٠. العدد المطبوع للطقم ١١؛ قائمة الموقع تتضمن ١٢ بطاقة. لم أغيّر العنوان المطبوع أو أحذف القطعة.'},
 ]
for c in crystals:
 if c['is_active'] and c['slug'] not in literals['catalogue_crystals']:extras.append({'slug':c['slug'],'note':'نسخة كريستال إضافية غير معروضة كموديل مستقل ضمن الموديلات الخمسة المسعّرة. قد تكون اختلاف أقلام أو لون؛ الكتالوج يسمح بتفاوتها حسب التوافر، لذلك تحتاج قرارك.'})
for e in extras:
 im=images[e['slug']];e.update(name=im['name'],image=im['url'],preview=Path(im['preview']).relative_to(OUT).as_posix(),link='http://localhost:5173/ar/'+('crystal/' if e['slug'] in crystalmap else 'products/')+e['slug'])
ar=json.loads((ROOT/'frontend/src/i18n/ar.json').read_text('utf8'))
marketing=['ضمان الجودة','تغليف فاخر','سرية تامة',ar['product']['shippingBody'],ar['trust']['line']]
topics={1:'الغلاف',2:'الفهرس — ليس مرجع عدد القطع',3:'الفهرس — ليس مرجع عدد القطع',4:'الفهرس — ليس مرجع عدد القطع',5:'غلاف خوزينه',6:'خوزينه: الوصف والمواصفات و١٣ قطعة / ٢٦٠٠٠',7:'قطع خوزينه',8:'غلاف تراست',9:'تراست: الوصف والمواصفات و١١ قطعة / ٩٠٠٠',10:'قطع تراست؛ نقل عنوان سكين فتح الأظرف حرفيًا',11:'تراست زيتي وأسود / ٩٠٠٠',12:'تراست فضي / ٩٠٠٠ وبني محمر / ١٠٥٠٠؛ الساعة اختيارية',13:'غلاف كارديان',14:'كارديان: الوصف والمواصفات و١٢ قطعة / ٨٠٠٠',15:'قطع كارديان',16:'كارديان بينو وكوادراد / ٨٠٠٠',17:'كارديان زيتي وسيلفر / ٨٠٠٠',18:'غلاف لييندا',19:'لييندا: الوصف والمواصفات؛ أعداد التجهيزات تعتمد صفحة ٢٢',20:'قطع لييندا',21:'ألوان لييندا',22:'لييندا: ١٣ قطعة / ١٥٥٠٠؛ بلوحة اسم ١٤ / ١٦٥٠٠؛ كريستال ١٤ / ١٧٠٠٠',23:'غلاف ليلك',24:'ليلك: الوصف والمواصفات و١٢ قطعة، يبدأ من ١٢٠٠٠',25:'قطع ليلك؛ العنوان المطبوع بالصفحة يقول تراست',26:'ليلك بدون ساعة / ١٢٠٠٠ وبساعة / ١٢٥٠٠',27:'غلاف لينورا',28:'لينورا: الوصف والمواصفات و١٠ قطع / ١٤٠٠٠',29:'قطع لينورا',30:'غلاف فلورا',31:'فلورا: الوصف والمواصفات و١١ قطعة / ١٤٠٠٠',32:'قطع فلورا؛ نقل عنوان حامل التقويم المكتبي حرفيًا',33:'غلاف ريفينادو',34:'ريفينادو: الوصف والمواصفات و١٢ قطعة / ١١٥٠٠',35:'قطع ريفينادو',36:'غلاف القطع المنفردة',37:'لوحات الاسم: هاند ميد ٢٥٠٠؛ كارديان ولييندا ١٠٠٠',38:'علب المناديل ٩٠٠؛ حامل التقويم دوبا ٥٥٠',39:'غلاف الكريستال',40:'مقلمة بساعة ١٨٠٠؛ بينور ٢٠٠٠؛ أرجنت ٢٤٠٠',41:'بيزنس كارد ٢٤٠٠؛ دياموند ١٥٠٠؛ الأقلام والألوان حسب التوافر',42:'التواصل والختام'}
report={'source_sha256':manifest['source_sha256'],'verified_sets':verified,'verified_standalone_prices':literals['standalone_prices'],'verified_crystal_prices':literals['catalogue_crystals'],'verified_live_page_hashes':verified_pages,'piece_copy_unchanged':True,'visibility_unchanged':True,'extras_for_decision':extras,'marketing_not_in_pdf':marketing,'pages':[{'page':i,'review':topics[i]} for i in range(1,43)],'limitations':['الصور النظيفة والخلفيات البنية والمقاسات المكتوبة بجانب الصور محفوظة وفق طلبك؛ بعض صور الموقع بزوايا مختلفة عن صور PDF.','الألوان المذكورة في الوصف محفوظة، لكن لا توجد صورة مستقلة لكل تركيب لون وتجهيز، ومنها ريفينادو البني.','نسخة لييندا ذات اللوحة المستطيلة لا يمكن اعتبار صورتها مطابقة للشكل البيضاوي المصور في صفحة ٢٢؛ لم تُحذف انتظارًا لقرارك.']}
topics[2]='نبذة عن كنت وأقسام الكتالوج'
report['pages'][1]['review']=topics[2]
(OUT/'final-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,cls=DjangoJSONEncoder),'utf8')
esc=html.escape
cards=''.join(f'<article><img src="{esc(e["preview"])}"><h3>{esc(e["name"])}</h3><p>{esc(e["note"])}</p><a href="{esc(e["link"])}">فتح المنتج</a><code>{esc(e["slug"])}</code></article>' for e in extras)
rows=''.join(f'<tr><td>{esc(e["name"])}</td><td>{e["piece_count"]}</td><td>{e["price"]:,}</td><td>{e["page"]}</td></tr>' for e in verified)
doc='''<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>مراجعة الكتالوج النهائي</title><style>body{font:18px/1.8 Arial;background:#f5f0e7;color:#272219;margin:25px auto;max-width:1100px;padding:20px}h1,h2{color:#664c2d}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:20px}article{padding:20px;background:white;border-radius:12px}img{width:100%;height:210px;object-fit:contain}code{display:block;font-size:12px;direction:ltr;overflow-wrap:anywhere}table{width:100%;border-collapse:collapse;background:white}td,th{padding:8px;border-bottom:1px solid #ddd;text-align:right}a{color:#755021}</style><h1>مراجعة الكتالوج النهائي — ٢٩ ديسمبر ٢٠٢٦</h1><p>المرجع: ملف 8 Collection Review (1).pdf، عدد ٤٢ صفحة. تم تحديث ١٣ سعرًا والتحقق من أسعار وأعداد ووصف ٢٤ تجهيزًا عبر واجهة بيانات الموقع، و١٢ سعرًا للقطع المنفردة و٥ أسعار للكريستال. أوصاف القطع وأسماؤها ومواصفاتها ومقاساتها محفوظة كما كانت عند بدء هذه المراجعة.</p><p>تم التحقق من تطابق ملفات الصفحات الـ٤٢ المنشورة مع النسخة الجديدة. الزيادات التالية لم تُحذف أو تُؤرشف. وجودها يعني أن الموقع لا يزال أوسع من محتوى الكتالوج.</p><p><a href="http://localhost:5173/ar/catalogue">فتح الكتاب التفاعلي</a></p><h2>الزيادات والاختلافات التي تنتظر قرارك</h2><div class="grid">'''+cards+'</div><h2>عبارات خدمات وتسويق بالموقع غير واردة في الكتالوج</h2><ul>'+''.join('<li>'+esc(s)+'</li>' for s in marketing)+'</ul><p>لم تُحذف هذه العبارات. نصوص التنقل والأزرار ليست ضمن هذه القائمة.</p><h2>الأسعار وعدد القطع</h2><table><tr><th>التجهيز</th><th>القطع</th><th>السعر ج.م</th><th>صفحة المصدر</th></tr>'+rows+'</table><h2>مراجعة صفحة بصفحة</h2><ol>'+''.join('<li>'+esc(topics[i])+' — صفحة الملف منشورة ومطابقة.</li>' for i in range(1,43))+'</ol><h2>حدود المطابقة والملاحظات</h2><ul>'+''.join('<li>'+esc(s)+'</li>' for s in report['limitations'])+'</ul></html>'
(OUT/'review.html').write_text(doc,'utf8')
print('Read-only verification passed. Review report ready.',flush=True)
