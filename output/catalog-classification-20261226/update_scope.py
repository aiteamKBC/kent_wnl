import json
from pathlib import Path
from catalog_scope import published_catalog
p=Path('output/catalog-classification-20261226')
snapshot=p/'catalog-snapshot.json'
d=published_catalog(json.loads(snapshot.read_text(encoding='utf8')))
assert sum(x['is_full_set'] for x in d['Product'])==19
assert len(d['Product'])==237 and len(d['CrystalProduct'])==12
snapshot.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
f=p/'export_catalog.py';s=f.read_text(encoding='utf-8-sig');s=s.replace('import os,sys,json','import os,sys,json\nfrom catalog_scope import published_catalog');s=s.replace("(out/'catalog-snapshot.json').write_text", "data=published_catalog(data)\n(out/'catalog-snapshot.json').write_text");f.write_text(s,encoding='utf8')
f=p/'build_report.py';s=f.read_text(encoding='utf-8-sig');s=s.replace('import json,html,collections','import json,html,collections\nfrom catalog_scope import published_catalog');s=s.replace("idx=lambda k:","d=published_catalog(d)\nidx=lambda k:")
s=s.replace('98 سجلًا مؤرشفًا محفوظة منفصلة. 333 علاقة مكونات تشمل الحالي والمؤرشف.',str(len(d['SetComponent']))+' علاقة مكونات للأطقم الحالية فقط.')
s=s.replace('المؤرشف لا يدخل قائمة طباعة الباركود الحالية. ','')
s='\n'.join(line for line in s.splitlines() if "body+=" not in line or "table(archive)" not in line)+'\n'
f.write_text(s,encoding='utf8')
print({k:len(v) for k,v in d.items()})
