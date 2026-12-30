import json,html,collections
from catalog_scope import published_catalog
from pathlib import Path
P=Path('output/catalog-classification-20261226'); d=json.loads((P/'catalog-snapshot.json').read_text(encoding='utf8'))
d=published_catalog(d)
idx=lambda k:{x['id']:x for x in d[k]}
products=idx('Product'); groups=idx('Collection'); finishes=idx('Finish'); types=idx('ProductType')
links=collections.defaultdict(list); components=collections.defaultdict(list); parents=collections.defaultdict(list)
for x in d['ProductFinishes']:links[x['product_id']].append(x['finish_id'])
for x in d['SetComponent']:components[x['set_id']].append(x);parents[x['piece_id']].append(x['set_id'])
rows=[]; issues=[]
def note(key,msg):issues.append({'المرجع':key,'الملاحظة':msg})
def sku(p,f=None):return f"KFT-{'SET' if p['is_full_set'] else 'PCS'}-{p['id']:06d}"+(f'-F{f:03d}' if f else '')
for p in d['Product']:
 key=f"Product:{p['id']}"; fs=links[p['id']]; g=groups[p['collection_id']]; archived=p['is_archived'] or g['is_archived']
 status='مؤرشف' if archived else ('حالي ظاهر' if p['is_active'] else 'حالي مخفي')
 if not p['code']:note(key,'كود الصنف الحالي فارغ')
 if not fs:note(key,'التشطيب غير محدد؛ يلزم مراجعته قبل اعتماد الباركود')
 if p['default_finish_id'] and p['default_finish_id'] not in fs:note(key,'التشطيب الافتراضي غير موجود في تشطيبات المنتج')
 if p['is_full_set']:
  total=sum(x['quantity'] for x in components[p['id']])
  if not total:note(key,'لا توجد مكونات مسجلة للطقم')
  elif p['piece_count']!=total:note(key,f"عدد القطع المسجل {p['piece_count']} لا يطابق مجموع المكونات {total}")
 for f in fs or [None]:
  dimensions=p['dimensions'] or ' × '.join(f'{label}: {p[field]} سم' for field,label in [('length_cm','طول'),('width_cm','عرض'),('height_cm','ارتفاع'),('diameter_cm','قطر')] if p.get(field) is not None)
  rows.append({'المرجع':key,'الحالة':status,'القسم':'أطقم مكتبية' if p['is_full_set'] else 'قطع مكتبية','النوع':types[p['product_type_id']]['name'],'المجموعة':g['name'],'اسم المنتج':p['name'],'التشطيب / اللون':finishes[f]['name'] if f else 'غير محدد','الخامة':p['materials'],'المقاس':dimensions or 'غير مسجل','الكود الحالي':p['code'],'SKU مقترح':sku(p,f),'اعتماد الباركود':'موقوف — أرشيف' if archived else 'مسودة — يحتاج اعتماد','البيع':'شراء مباشر' if p['is_purchasable'] else 'طلب عرض سعر / غير مفعل للشراء','السعر المسجل':p['price_egp'],'المخزون':'غير متتبع' if not p['track_stock'] else p['stock_quantity'],'أطقم تحتوي القطعة':', '.join(str(x) for x in sorted(set(parents[p['id']]))),'رابط السجل':'/ar/products/'+p['slug']})
for p in d['CrystalProduct']:
 key=f"CrystalProduct:{p['id']}"
 rows.append({'المرجع':key,'الحالة':'حالي ظاهر' if p['is_active'] else 'حالي مخفي','القسم':'كريستال وحوامل وأقلام','النوع':'وحدة كريستال مكتبية مركبة','المجموعة':'كريستال','اسم المنتج':p['name_ar'],'التشطيب / اللون':{'gold':'ذهبي','silver':'فضي'}.get(p['color'],p['color']),'الخامة':p['materials_ar'],'المقاس':p['dimensions_ar'] or 'غير مسجل','الكود الحالي':'لا يوجد حقل SKU في النموذج','SKU مقترح':f"KFT-CRY-{p['id']:06d}",'اعتماد الباركود':'مسودة — يحتاج اعتماد','البيع':'شراء مباشر' if p['is_purchasable'] else 'طلب عرض سعر / غير مفعل للشراء','السعر المسجل':p['price'],'المخزون':'غير متتبع' if not p['track_stock'] else p['stock_quantity'],'أطقم تحتوي القطعة':'غير مسجلة','رابط السجل':p['slug']})
 note(key,'نموذج الكريستال لا يحتوي حقل SKU؛ المقترح محفوظ في التقرير فقط')
for r in rows:
 if r['المقاس']=='غير مسجل':note(r['المرجع'],'المقاس غير مسجل؛ لا نفترض اختلاف مقاسات غير موجود في البيانات')
rels=[]
for x in d['SetComponent']:
 s=products[x['set_id']];p=products[x['piece_id']];f=x['finish_id'];registered=links[p['id']]
 match=f if f in registered else registered[0] if not f and len(registered)==1 else None
 rels.append({'رقم الطقم':s['id'],'الطقم':s['name'],'حالة الطقم':'مؤرشف' if s['is_archived'] else 'حالي','رقم القطعة':p['id'],'القطعة':p['name'],'التشطيب المسجل':finishes[f]['name'] if f else 'غير محدد','الكمية':x['quantity'],'SKU القطعة المقترح':sku(p,match) if match else 'يحتاج تحديد التشطيب'})
 if f and f not in registered:note(f"SetComponent:{x['id']}",'تشطيب المكون غير مسجل ضمن تشطيبات القطعة')
assert len({r['SKU مقترح'] for r in rows})==len(rows)
assert {r['المرجع'] for r in rows}=={f'Product:{x}' for x in products}|{f"CrystalProduct:{x['id']}" for x in d['CrystalProduct']}
(P/'classification.json').write_text(json.dumps({'products':rows,'components':rels,'issues':issues},ensure_ascii=False,indent=2),encoding='utf8')
def table(records):
 if not records:return '<p>لا يوجد</p>'
 cols=list(records[0]);esc=lambda x:html.escape('' if x is None else str(x))
 return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(c)+'</th>' for c in cols)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(r.get(c))+'</td>' for c in cols)+'</tr>' for r in records)+'</tbody></table></div>'
current=[r for r in rows if r['الحالة']!='مؤرشف'];archive=[r for r in rows if r['الحالة']=='مؤرشف']
body='''<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><title>تصنيف كتالوج Kent — مراجعة الباركود</title><style>body{font-family:Tahoma,Arial;background:#f6f3ed;color:#242c30;margin:30px}h1,h2{color:#51402a}.card{background:white;border-radius:12px;padding:22px;margin:20px 0}.scroll{overflow:auto;max-height:650px}table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:10px;border:1px solid #ddd;min-width:100px;text-align:right}th{background:#443a2d;color:white;position:sticky;top:0}tr:nth-child(even){background:#faf8f2}input{padding:14px;width:70%;margin:16px 0}p,li{line-height:1.9}a{color:#76520d}</style><h1>تصنيف المنتجات وتجهيز أكواد الأصناف</h1><p>لقطة البيانات: 26 ديسمبر 2026 · مسودة مراجعة · قراءة فقط من قاعدة البيانات</p><div class="card"><h2>نتيجة الجرد</h2><p>19 طقمًا + 218 قطعة مكتبية + 12 منتج كريستال = 249 منتجًا حاليًا. 217 علاقة مكونات للأطقم الحالية فقط.</p><p>كل سجل حالي له نسخة تشطيب واحدة في البيانات. الأكواد المقترحة فريدة داخل هذا الجرد، وليست باركودات معتمدة أو أرقام GTIN. لم نغيّر أي منتج أو سعر أو مخزون أو رابط بالموقع.</p><h2>قواعد التصنيف</h2><ul><li>SET للطقم، PCS للقطعة، CRY للكريستال. الرقم هو معرّف السجل الحالي، وF معرّف التشطيب. لا تتغير الهوية عند تغيير الاسم أو السعر.</li><li>النوع والمجموعة والخامة والمقاس أعمدة مستقلة؛ لا ندمج منتجات متشابهة الاسم تلقائيًا.</li><li>الطقم له هوية مستقلة عن مكوناته. القطعة المشتركة تستخدم نفس SKU في كل الأطقم. الكميات في روابط المكونات ليست مخزونًا إضافيًا.</li><li>منتج الكريستال المركب يُعامل كوحدة البيع المسجلة. لا ننشئ أكواد مستقلة للأقلام أو الحوامل المصاحبة دون وجود أصناف مستقلة مؤكدة.</li><li>المنتجات غير المفعلة للشراء تظل ضمن الجرد، مع توضيح حالتها.</li><li>المخزون الحالي على مستوى المنتج وليس التشطيب؛ لا نفترض مخزونًا منفصلًا لكل لون. لا يوجد حقل باركود في النماذج الحالية، وكل أكواد المنتجات الحالية فارغة.</li><li>قبل الطباعة: تأكيد وحدة البيع والمقاس والخامة والتشطيب، ومراجعة أي باركود موجود على العبوات. تحديد الاستخدام الداخلي أو متطلبات المتاجر الخارجية ما زال معلقًا.</li></ul></div><label>بحث في الجداول: <input id="search" placeholder="اسم المنتج، المجموعة، الكود، أو الملاحظة"></label>'''
body+='<section class="card"><h2>الأصناف الحالية — مقترحات الأكواد</h2>'+table(current)+'</section>'
body+='<section class="card"><h2>مكونات الأطقم — بدون تكرار هوية القطعة</h2>'+table(rels)+'</section>'
body+='<section class="card"><h2>ملاحظات تستلزم مراجعة</h2>'+table(issues)+'</section>'
body+='''<script>document.getElementById('search').addEventListener('input',e=>{const q=e.target.value.trim().toLowerCase();document.querySelectorAll('tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(q))})</script></html>'''
(P/'catalog-classification.html').write_text(body,encoding='utf8')
print(json.dumps({'current_rows':len(current),'archived_rows':len(archive),'component_rows':len(rels),'issues':len(issues),'issue_types':dict(collections.Counter(x['الملاحظة'] for x in issues))},ensure_ascii=False))
