import json,html
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/catalogue-full-review'
r=json.loads((OUT/'final-review.json').read_text('utf8'))
ar=json.loads((ROOT/'frontend/src/i18n/ar.json').read_text('utf8'))
r['extra_ui_claims']=['ضمان الجودة','تغليف فاخر','سرية تامة',ar['product']['shippingBody'],ar['trust']['line']]
r['extra_ui_claims_note']='نصوص خدمة وتسويق عامة موجودة بالموقع وليست من وصف الأطقم في الكتالوج؛ محفوظة لقرار المستخدم، ولا تُعامل كمواصفات منتج موثقة بالـPDF.'
(OUT/'final-review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
p=OUT/'review.html';s=p.read_text('utf8')
block='<h2>نصوص عامة زيادة عن الكتالوج</h2><p>'+r['extra_ui_claims_note']+'</p><ul>'+''.join('<li>'+html.escape(x)+'</li>' for x in r['extra_ui_claims'])+'</ul>'
if '<h2>نصوص عامة زيادة' not in s:s=s.replace('<h2>تطابق الأسعار',block+'<h2>تطابق الأسعار')
p.write_text(s,'utf8')
print('Added general shipping, packaging and marketing claims to the extras report.')
