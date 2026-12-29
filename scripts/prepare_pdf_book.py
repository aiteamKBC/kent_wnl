"""Render the supplied PDF without changing its content; record source/page hashes."""
from pathlib import Path
import hashlib
import json
import argparse
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--source')
parser.add_argument('--output')
args=parser.parse_args()
SOURCE=Path(args.source) if args.source else next(Path('G:/Downloads').glob('*8 Collection Review.pdf'))
OUT=Path(args.output) if args.output else ROOT/'output/catalogue-full-review/book'
OUT.mkdir(parents=True,exist_ok=True)
digest=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
doc=pdfium.PdfDocument(str(SOURCE))
rows=[]
texts=[]
for i in range(len(doc)):
 name=f'page-{i+1:02}.webp'
 target=OUT/name
 page=doc[i]
 textpage=page.get_textpage()
 texts.append({'page':i+1,'text':textpage.get_text_range()})
 textpage.close()
 if not target.exists():
  image=page.render(scale=1.25).to_pil().convert('RGB')
  image.save(target,'WEBP',quality=92,method=5)
 raw=target.read_bytes()
 rows.append({'number':i+1,'file':name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
 print('Rendered page',i+1,flush=True)
 page.close()
(OUT/'manifest.json').write_text(json.dumps({'source':SOURCE.name,'source_sha256':digest,'source_bytes':SOURCE.stat().st_size,'page_count':len(rows),'pages':rows},ensure_ascii=False,indent=2),'utf8')
(OUT/'pdf-text.json').write_text(json.dumps(texts,ensure_ascii=False,indent=2),'utf8')
print('Complete',len(rows),'pages;',sum(r['bytes'] for r in rows),'bytes')
