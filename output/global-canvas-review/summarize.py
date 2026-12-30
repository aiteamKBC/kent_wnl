import json
from pathlib import Path
out=Path('output/global-canvas-review');data=json.loads((out/'routes.json').read_text('utf8'))
rows=data['routes']; failures=[]
for r in rows:
 expected='rgb(248, 242, 235)' if r['theme']=='light' else 'rgb(30, 24, 22)'
 if r['base']!=expected or not r['canvas'] or r['bodyBefore'] not in ['none','normal']:
  failures.append(r)
paths=list(dict.fromkeys('/'.join(r['url'].split('/')[2:]) for r in rows))
lines=['# تغطية المسارات الفعلية','',
 'الاختبار فتح المسارات مباشرة في Chromium، في العربية والإنجليزية، والوضعين، بعرضي 390 و1440. يقيس القالب المشترك حتى في حالات التحميل والفراغ، وليس اختبارًا شاملًا لكل عمليات البيع. تم استخراج slugs المجموعات والكريستال من API الفعلي للقراءة فقط.','',
 '| المسار بعد `/:lang` | Light AR/EN | Dark AR/EN |','|---|---|---|']
for path in paths:
 cells=[]
 for theme in ['light','dark']:
  subset=[r for r in rows if '/'.join(r['url'].split('/')[2:])==path and r['theme']==theme]
  cells.append('تم — 4 فحوص' if len(subset)==4 and not any(r in failures for r in subset) else 'راجع JSON')
 lines.append(f'| `{path or "(الرئيسية)"}` | {cells[0]} | {cells[1]} |')
lines += ['',f'إجمالي: {len(rows)} فحص. إخفاقات لون/قالب الخلفية: {len(failures)}. أخطاء JavaScript: {len(data["errors"])}.',
 '', 'المسارات القانونية الثلاثة صفحات placeholder موجودة أصلًا. لا توجد مسارات مستقلة لتسجيل الدخول أو إنشاء حساب أو استعادة كلمة المرور أو wishlist في router الحالي. الطلبات متاحة عبر `/orders`، والبحث والتصنيف عبر `/products`.',
 '', 'نتائج التفاعلات:', '```json',json.dumps(data['interactions'],indent=2),'```',
 '', 'Overflow المرصود:', '```json',json.dumps([{'url':r['url'],'theme':r['theme'],'width':r['width']} for r in rows if r['overflow']],indent=2),'```']
(out/'route-coverage.md').write_text('\n'.join(lines),encoding='utf8')
print(json.dumps({'views':len(rows),'canvas_failures':len(failures),'runtime_errors':data['errors'],'overflow_count':sum(r['overflow'] for r in rows),'interactions':data['interactions']},indent=2))
