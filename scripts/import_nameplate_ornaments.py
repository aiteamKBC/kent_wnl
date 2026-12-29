"""Extract only the top-left ornaments from the supplied CAD drawing; no redrawing."""
import json,hashlib
from pathlib import Path
import ezdxf
from ezdxf import bbox,path
ROOT=Path(__file__).resolve().parents[1]
source=Path('G:/Downloads/الاشكال الجديده (1).dxf')
doc=ezdxf.readfile(source);entities=list(doc.modelspace());extent=bbox.extents(entities,fast=False);scale=3000/extent.size.x
records=[]
for e in entities:
 b=bbox.extents([e],fast=False)
 records.append((e,(50+(b.extmin.x-extent.extmin.x)*scale,50+(extent.extmax.y-b.extmax.y)*scale,50+(b.extmax.x-extent.extmin.x)*scale,50+(extent.extmax.y-b.extmin.y)*scale)))
regions=[('flourish', (45,45,135,82))]
for r,(top,bottom) in enumerate([(70,108),(108,148),(148,190),(195,232),(232,269),(269,303),(303,338)],1):
 edges=[300,354,390,428,465] if r<3 else ([319,359,405,460] if r==3 else [300,340,380,420,460])
 for c,(left,right) in enumerate(zip(edges,edges[1:]),1):regions.append(('corner',(left,top,right,bottom)))
for top,bottom in [(338,382),(382,419),(419,452),(452,492),(492,536)]:
 for left,right in [(298,358),(358,422),(422,497)]:regions.append(('corner',(left,top,right,bottom)))
for top,bottom in [(55,100),(105,158),(165,215),(218,268),(270,323),(325,378),(380,431),(434,485),(490,541)]:regions.append(('divider',(525,top,830,bottom)))
for top,bottom in [(100,155),(160,211),(213,265),(266,316),(325,393)]:regions.append(('divider',(950,top,1480,bottom)))
result=[];used=set()
for kind,region in regions:
 selected=[e for e,b in records if region[0] <= (b[0]+b[2])/2 < region[2] and region[1] <= (b[1]+b[3])/2 < region[3]]
 if not selected:raise ValueError(('Empty',region))
 b=bbox.extents(selected,fast=False);w=b.size.x;h=b.size.y
 paths=[]
 for e in selected:
  if e.dxf.handle in used:raise ValueError('Duplicate')
  used.add(e.dxf.handle)
  points=list(path.make_path(e).flattening(.001))
  paths.append([[round((p.x-b.extmin.x)*25.4,4),round((b.extmax.y-p.y)*25.4,4)] for p in points])
 result.append({'id':f'cad-{len(result)+1:02}', 'kind':kind,'width':round(w*25.4,4),'height':round(h*25.4,4),'paths':paths})
manifest={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'units':'mm','ornaments':result}
raw=json.dumps(manifest,separators=(',',':'))+'\n'
for dest in ['frontend/src/lib/nameplateOrnaments.json','backend/apps/orders/engraving_ornaments.json']:(ROOT/dest).write_text(raw,encoding='utf8')
# Review sheet is a vector rendering of the extracted CAD entities.
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="'+str(((len(result)+3)//4)*120)+'">','<rect width="100%" height="100%" fill="#f7efe2"/>']
for i,o in enumerate(result):
 x=(i%4)*300;y=(i//4)*120;s=min(260/o['width'],78/o['height']);parts.append(f'<text x="{x+15}" y="{y+18}">{o["id"]} {o["kind"]}</text>')
 for pts in o['paths']:
  p=' '.join(f'{x+20+px*s},{y+30+py*s}' for px,py in pts);parts.append(f'<polyline points="{p}" fill="none" stroke="#302117" stroke-width=".7"/>')
parts.append('</svg>');(ROOT/'output/nameplate-options/ornaments.svg').write_text(''.join(parts))
print(f'Extracted {len(result)} ornaments, {len(used)} source entities, {len(raw)} bytes')

