import os,sys,json,html
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/catalogue-full-review'
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from apps.catalog.models import Product,Collection,CrystalProduct,SetComponent
from django.core.serializers.json import DjangoJSONEncoder
Product.objects.filter(slug='trust-brown-card-tray').rewrite(False).update(name='حامل التقويم المكتبي',name_ar='حامل التقويم المكتبي',name_en='Desk calendar holder')
Product.objects.filter(slug='trust-brown-set').rewrite(False).update(subtitle='11 قطعة',subtitle_ar='11 قطعة',subtitle_en='11 pieces')
Product.objects.filter(slug='velora-set').update(card_title='Filora')
before=json.loads((OUT/'before.json').read_text('utf8'))
products=list(Product.objects.rewrite(False).values(*[f.attname for f in Product._meta.fields]));collections=list(Collection.objects.values());crystals=list(CrystalProduct.objects.values())
cs={c['id']:c for c in collections};old={p['id']:p for p in before['Product']}
dims=['dimensions','dimensions_ar','dimensions_en','shape','length_cm','width_cm','height_cm','diameter_cm']
normal=lambda x:json.loads(json.dumps(x,cls=DjangoJSONEncoder))
for p in products:
 if p['id'] in old:assert all(normal(p[k])==old[p['id']][k] for k in dims),p['slug']
active=[p for p in products if p['is_active'] and not p['is_archived'] and not cs[p['collection_id']]['is_archived']]
assert {p['id'] for p in before['Product'] if p['is_active'] and not p['is_archived'] and not cs[p['collection_id']]['is_archived']} <= {p['id'] for p in active}
prices={'joooz-set':(26000,13),'linora-set':(14000,10),'velora-set':(13500,11),'refinado-set':(11500,12)}
for slug in ['trust','trust-black','silver']:prices[slug+'-set']=(9000,11)
prices['trust-brown-set']=(10000,11)
for slug in ['doba','green','silver-v2','cardian-bino','quadrad']:prices[slug+'-set']=(8000,12)
for slug in ['lilac','lilac-brown']:prices[slug+'-set']=(11500,12);prices[slug+'-clock-set']=(12000,12)
prices['leyenda-brown-set']=(14500,13)
for slug in ['leyenda','leyenda-black','leyenda-brown-oval','leyenda-brown-nameplate']:prices[slug+'-set']=(16000,14)
for slug in ['leyenda-black-crystal','leyenda-brown-crystal']:prices[slug+'-set']=(16500,14)
expected={p['slug']:p for p in active if p['is_full_set']}
assert set(expected)==set(prices)
def check(slug):
 with urlopen('http://localhost:5173/api/products/'+slug+'/?lang=ar&inline_color=1',timeout=120) as r:d=json.load(r)
 price,count=prices[slug];p=expected[slug]
 assert float(d['price'])==price and d['piece_count']==count,slug
 assert d['description']==p['description_ar'] and d['materials']==p['materials_ar'],slug
 assert not d['care'],slug
 return {'slug':slug,'name':d['name'],'price':price,'piece_count':count,'components':[{'slug':c['slug'],'name':c['name'],'quantity':c['quantity']} for c in d['components']]}
with ThreadPoolExecutor(max_workers=3) as pool:verified=list(pool.map(check,prices))
catalogue_crystals={'gold-watch-cards-pen':1800,'gold-watch-black-pen':2000,'silver-watch-black-base-2pens':2400,'gold-watch-cards-thin-pen':2400,'gold-crystal-watch':1500}
standalone_prices={'doba-note-holder':550,'cardian-bino-note-holder':550,'doba-nameplate':1000,'doba-tissue-box':900,'handmade-gold-nameplate':2500,'cardian-bino-tissue-box':900,'cardian-bino-nameplate':1000,'handmade-brown-nameplate':2500,'leyenda-black-nameplate':1000,'leyenda-oval-nameplate':1000,'quadrad-tissue-box':900,'quadrad-nameplate':1000}
for p in active:
 if p['slug'] in standalone_prices:assert float(p['price_egp'])==standalone_prices[p['slug']],p['slug']
for c in crystals:
 if c['slug'] in catalogue_crystals:assert float(c['price'])==catalogue_crystals[c['slug']],c['slug']
extras=[{'slug':'marron-serving-box','category':'منتج غير وارد في الكتالوج','note':'علبة تقديم حلوى مارون — لا مقابل لها في صفحات القطع أو الأطقم.'}, {'slug':'joooz-letter-holder','category':'سجل زائد أو صورة مكررة','note':'مسجل باسم حامل خطابات، وصورته مقلمة مكررة من الجوز. احتفظت بالمنتج للمراجعة، وصححت قائمة الطقم بإضافة سكين الأظرف من صورة PDF الأصلية.'}, {'slug':'leyenda-brown-nameplate-set','category':'تجهيز إضافي يحتاج قرارك','note':'حامل الاسم المستطيل غير المعروض في صورة تجهيز حامل الاسم بصفحة ٢٢؛ الكتالوج يعرض البيضاوي. السعر العام لحامل الاسم موجود، لكن هذا الشكل غير موثق بصورة في الملف.'}, {'slug':'leyenda-brown-nameplate','category':'قطعة التجهيز الإضافي','note':'حامل الاسم المستطيل التابع للتجهيز السابق؛ احتفظت به دون حذف.'}]
for c in crystals:
 if c['is_active'] and c['slug'] not in catalogue_crystals:
  note='نسخة إضافية غير معروضة كمنتج مستقل ضمن موديلات الكريستال الخمسة المسعرة. قد تكون اختلاف قلم أو لون؛ الكتالوج يسمح بتفاوت الأقلام والألوان حسب التوافر، لذلك القرار لك.'
  if c['slug'] in ('silver-watch-cards-thin','silver-watch-cards-thick-pen'):note+=' تنبيه: الصورة الرئيسية الحالية تعرض الأقلام وحدها رغم أن اسم المنتج ساعة مع حامل كروت.'
  extras.append({'slug':c['slug'],'category':'نسخة كريستال إضافية','note':note})
images={r['slug']:r for r in json.loads((OUT/'images.json').read_text('utf8'))}
extras.append({'slug':'trust-brown-letter-opener','category':'اختلاف بين قائمة القطع وصورة التجهيز','note':'سكين مستقل ضمن بطاقات تراست البني، بالإضافة إلى العلبة المسماة سكين فتح الأظرف حرفيًا في صفحة ١٠. العدد المعتمد ١١ من صفحة التفاصيل؛ احتفظت بالسجل الموجود ليكون القرار لك، ولم أحوّل الصورة إلى عدد جديد.'})
by_slug={p['slug']:p for p in active};by_slug.update({c['slug']:c for c in crystals})
for e in extras:
 r=by_slug[e['slug']];e['name']=r['name_ar'];e['image']=images[e['slug']]['url'];e['link']='http://localhost:5173/ar/'+('crystal/' if e['slug'] in {c['slug'] for c in crystals} else 'products/')+e['slug']
report={'verified_sets':verified,'verified_crystal_prices':catalogue_crystals,'dimensions_unchanged':True,'no_extra_products_archived_or_deleted':True,'active_product_count':len(active),'active_crystals':sum(c['is_active'] for c in crystals),'extras_for_decision':extras,'source_count_notes':['الأعداد مأخوذة من صفحات التفاصيل والتجهيزات، لا من الفهرس.','الجوز ١٣ قطعة في صفحة ٦؛ قائمة الصفحة ٧ تضم ١١ نوعًا ومن بينها حامل الأظرف مع قلمين.','تراست ١١ بحسب صفحة ٩؛ البني ١٠٠٠٠ والساعة اختيارية بحسب صفحة ١٢. قائمة بطاقات البني بها سكين إضافي مستقل لم يُحذف انتظارًا لقرار المستخدم.','لييندا ١٣ و١٤ حسب صفحة تقسيمة الأسعار ٢٢.'],'limitations':['اللون البني لريڤينادو مذكور في وصف المنتج كما في PDF، ولا توجد له صورة مستقلة موثقة لإنشاء اختيار مصوّر.','الألوان المسموح بها مذكورة في الوصف، وبعض تركيبات اللون والتجهيز بالموقع غير مصورة كلٌ على حدة في الكتالوج.']}
(OUT/'final-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,cls=DjangoJSONEncoder),'utf8')
esc=html.escape
cards=''.join('<article><img src="'+esc(e['image'])+'"><h3>'+esc(e['name'])+'</h3><b>'+esc(e['category'])+'</b><p>'+esc(e['note'])+'</p><a href="'+esc(e['link'])+'">فتح المنتج</a><code>'+esc(e['slug'])+'</code></article>' for e in extras)
rows=''.join('<tr><td>'+esc(x['name'])+'</td><td>'+str(x['piece_count'])+'</td><td>'+format(x['price'],',')+'</td></tr>' for x in verified)
doc='''<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><title>مراجعة الكتالوج والموقع</title><style>body{font:17px/1.8 Arial;background:#f5f0e7;color:#272219;margin:40px auto;max-width:1200px;padding:20px}h1,h2{color:#664c2d}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:20px}article{padding:20px;background:white;border-radius:12px}img{width:100%;height:220px;object-fit:contain}code{display:block;font-size:12px;direction:ltr;overflow-wrap:anywhere}table{width:100%;border-collapse:collapse;background:white}td,th{padding:8px;border-bottom:1px solid #ddd;text-align:right}a{color:#755021}</style><h1>مراجعة الكتالوج والموقع</h1><p>المصدر: ملف Premium Portrait Catalogue — 8 Collection Review، ٤٢ صفحة. الأعداد والأسعار من صفحات التفاصيل. المقاسات محفوظة، ولم يُحذف أو يؤرشف أي منتج زائد.</p><p><a href="http://localhost:5173/ar/catalogue">افتح الكتاب التفاعلي</a></p><h2>منتجات وتجهيزات تنتظر قرارك</h2><p>القائمة تميّز الزيادة المؤكدة عن اختلافات الأقلام والألوان غير المصورة على حدة؛ الأخيرة لا تعني بالضرورة موديلات مختلفة.</p><div class="grid">'''+cards+'</div><h2>تطابق الأسعار والأعداد: ٢٤ تجهيزًا</h2><table><tr><th>الطقم</th><th>عدد القطع</th><th>السعر بالجنيه</th></tr>'+rows+'</table><h2>ملاحظات المصدر والاكتمال</h2><ul>'+''.join('<li>'+esc(x)+'</li>' for x in report['source_count_notes']+report['limitations'])+'</ul><p>تم التحقق من الوصف والخامات المعروضة عبر واجهة الموقع، وأسعار موديلات الكريستال الخمسة. صور صفحات الملف الأصلية معروضة كاملة في قسم الكتالوج.</p></html>'
(OUT/'review.html').write_text(doc,'utf8')
print('Verified 24 set prices/counts/descriptions, 5 crystal prices, unchanged sizes, and preserved extras. Report ready.')
