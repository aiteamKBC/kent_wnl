from pathlib import Path
from pypdf import PdfReader
import json
p=next(Path('G:/Downloads').glob('*8 Collection Review.pdf'))
r=PdfReader(p)
print('pages',len(r.pages),flush=True)
rows=[]
for i,page in enumerate(r.pages):
 t=page.extract_text()
 rows.append({'page':i+1,'text':t})
 print(i+1,len(t),flush=True)
Path('output/catalogue-price-audit/pdf-text.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
