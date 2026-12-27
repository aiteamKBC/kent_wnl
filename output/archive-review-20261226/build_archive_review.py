import json,collections,html
from pathlib import Path
folder=Path('output/archive-review-20261226');d=json.loads((folder/'source.json').read_text(encoding='utf8'))
p={x['id']:x for x in d['products']};g={x['id']:x for x in d['collections']};a={i for i,x in p.items() if x['is_archived']};current={i for i,x in p.items() if x['is_full_set'] and x['is_active'] and not x['is_archived']}
assert len(a)==98 and len(current)==19
members=collections.defaultdict(set)
for x in d['components']:members[x['set_id']].add(x['piece_id'])
forward=[x for x in d['components'] if x['set_id'] in current and x['piece_id'] in a]
assert not forward
lines=['# أسماء السجلات المؤرشفة وعلاقتها بالأطقم الحالية','', 'مراجعة قراءة فقط بتاريخ 26 ديسمبر 2026. هذا ملف توضيحي منفصل، وليس إعادة إدراج في تصنيف الباركود الحالي.','', '**98 سجلًا = 10 أطقم + 88 قطعة. لا توجد قطعة مؤرشفة مستخدمة ضمن مكونات الـ19 طقم الحاليين.**','','## ارتباط فعلي عبر نفس القطعة']
shared=[]
for aid in sorted(a):
 if not p[aid]['is_full_set']:continue
 for cid in sorted(current):
  overlap=members[aid]&members[cid]
  if overlap:
   shared.append((aid,cid,len(overlap)))
   lines+=['',f"- **{p[aid]['name']} (مؤرشف #{aid})** ↔ **{p[cid]['name']} (حالي #{cid})**: {len(overlap)} قطع مشتركة بنفس معرّفات السجلات.", '  - '+ '، '.join(p[i]['name']+f' (#{i})' for i in sorted(overlap))]
lines+=['','## سجلات مؤرشفة داخل نفس مجموعات الأطقم الحالية']
for gid in sorted({p[i]['collection_id'] for i in current}):
 archived=[p[i] for i in sorted(a) if p[i]['collection_id']==gid]
 if archived:lines+=['',f"- **{g[gid]['name']}**: "+'، '.join(x['name']+f" (#{x['id']})" for x in archived)]
lines+=['','## تشابه أسماء لا يثبت أنه نفس المنتج','','- «طقم مكتب سيلفر» المؤرشف #202 له نفس اسم الطقم الحالي #165، لكنهما سجلان مختلفان ومجموعتان مختلفتان (#22 و#19).','- «ريفينادو بلاك» يشبه اسم «ريفينادو» الحالي؛ و«دوب» يشبه «دوبا»؛ و«ليندا تشيري» يشبه عائلة «لييندا». هذه تشابهات أسماء فقط، وليست دليل تطابق أو مبررًا للدمج.','','## الأسماء الـ98 كاملة حسب المجموعة']
count=0
for gid in sorted({p[i]['collection_id'] for i in a}):
 entries=[p[i] for i in sorted(a) if p[i]['collection_id']==gid]
 lines+=['',f"### {g[gid]['name']} — {len(entries)} سجلًا",'', '| رقم السجل | النوع | الاسم المسجل |','|---|---|---|']
 for x in entries:
  count+=1;lines.append(f"| {x['id']} | {'طقم' if x['is_full_set'] else 'قطعة'} | {x['name']} |")
assert count==98
lines+=['','لم تُحذف أو تُعدّل أي سجلات من قاعدة البيانات. الارتباطات المذكورة تخص المكونات والمجموعات فقط؛ لم تتضمن هذه المراجعة تدقيق ارتباطات الطلبات التاريخية.']
(folder/'archived-names-and-links.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
body='<html lang="ar" dir="rtl"><meta charset="utf-8"><title>الأسماء المؤرشفة وروابطها</title><style>body{font-family:Tahoma;line-height:1.9;margin:32px;background:#faf8f2}pre{white-space:pre-wrap;font:inherit}</style><pre>'+html.escape('\n'.join(lines))+'</pre></html>'
(folder/'archived-names-and-links.html').write_text(body,encoding='utf8')
print('shared',shared,'total',count,'archived sets',sum(p[i]['is_full_set'] for i in a))
