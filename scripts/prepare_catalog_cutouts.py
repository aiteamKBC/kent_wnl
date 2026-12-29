"""Offline catalogue matte audit. Preserve original files and product pixels.
Only neutral photographic ground connected to the perimeter is removed.
Reviewed overrides select enclosed ground or protect reflective product areas.
"""
import json,sys,hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw
from home_studio_frame import frame_subject
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/catalog-cutout-review';OUT.mkdir(exist_ok=True)
DEST=ROOT/'frontend/src/assets/catalog-cutouts';DEST.mkdir(exist_ok=True)
assets=json.loads((ROOT/'output/catalog-reference-20261227/assets.json').read_text('utf8'))
plan=json.loads((ROOT/'output/catalog-reference-20261227/plan.json').read_text('utf8'))
meta={im['storage_name']:{'slug':p['slug'],'type':p['product_type'],'set':p['is_full_set']} for p in plan['products'] for im in p['images']}
overrides=json.loads((ROOT/'scripts/catalog_cutout_rules.json').read_text('utf8'))
applied=json.loads((OUT/'applied-rules.json').read_text('utf8')) if (OUT/'applied-rules.json').exists() else {}
faces=json.loads((ROOT/'frontend/src/lib/referenceNameplateFaces.json').read_text('utf8'))
cv2.setNumThreads(1)
def prepare(item):
 key,entry=item
 source=Path(entry['path']);identity=Path(key).stem
 info=meta.get(key,{})
 kind='dimensions' if source.parent.name=='03_With_Dimensions' else 'sets' if source.parent.name=='01_Full_Set' else 'pieces'
 target=DEST/f'{identity}.webp'
 record={'key':identity,'source':key,'path':str(source),'kind':kind,**info,'sha256':entry['sha256']}
 raw_target=DEST/f'{identity}-canvas.webp'
 needs_canvas=identity in faces or (info.get('type')==3 and kind!='dimensions')
 if target.exists() and '--refresh' not in sys.argv and overrides.get(identity)==applied.get(identity) and (not needs_canvas or raw_target.exists()):
  try:return {**record,'size':list(Image.open(target).size),'bytes':target.stat().st_size}
  except OSError:pass
 im=Image.open(source).convert('RGB');im.thumbnail((1600,1600));rgb=np.array(im);h,w=rgb.shape[:2]
 rule=overrides.get(identity,{})
 neutral=(rgb.max(2).astype(int)-rgb.min(2)<22)
 threshold=rule.get('threshold',175)
 perimeter=np.concatenate([rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]])
 threshold=min(threshold,float(np.median(perimeter.min(1)))-5)
 candidate=((rgb.min(2)>threshold)&neutral).astype('uint8')
 protect=np.zeros((h,w),np.uint8)
 for polygon in rule.get('protect',[]):
  points=np.array(polygon,np.float32)*[w/1000,h/1000]
  cv2.fillPoly(protect,[points.astype(np.int32)],1)
 candidate[protect>0]=0
 _,labels=cv2.connectedComponents(candidate,connectivity=8)
 selected=set(np.concatenate([labels[0],labels[-1],labels[:,0],labels[:,-1]]));selected.discard(0)
 for x,y in rule.get('seeds',[]):selected.add(labels[round(y*h/1000),round(x*w/1000)])
 selected.discard(0);bg=np.isin(labels,list(selected))
 if rule.get('enclosed_neutral_ground'):bg=candidate>0
 if rule.get('refine') and bg.any() and (~bg).any():
  # Resolve pale product material versus the thin photographic ground shadow.
  # Product interiors are hard foreground seeds; only boundary pixels are fitted.
  fg=(~bg).astype('uint8')
  core=cv2.erode(fg,np.ones((13,13),np.uint8))>0
  mask=np.where(bg,cv2.GC_BGD,cv2.GC_PR_FGD).astype('uint8')
  band=(cv2.dilate(fg,np.ones((5,5),np.uint8))>0)&bg
  mask[band]=cv2.GC_PR_BGD
  mask[core|((rgb.min(2)<160)&~bg)|(protect>0)]=cv2.GC_FGD
  cv2.grabCut(rgb,mask,None,np.zeros((1,65)),np.zeros((1,65)),3,cv2.GC_INIT_WITH_MASK)
  bg=(mask==cv2.GC_BGD)|(mask==cv2.GC_PR_BGD)
 if rule.get('keep'):
  keep=np.zeros((h,w),np.uint8)
  for polygon in rule['keep']:
   cv2.fillPoly(keep,[(np.array(polygon)*[w/1000,h/1000]).astype(np.int32)],1)
  bg=keep==0
 alpha=np.where(bg,0,255).astype('uint8');refined=rgb.astype(float)
 alpha[bg]=0 if rule.get('keep') or rule.get('enclosed_neutral_ground') else np.clip(250-rgb[bg].mean(1),0,255).astype('uint8');refined[bg]=0
 edge_width=rule.get('edge',3)
 edge=(cv2.dilate(bg.astype('uint8'),np.ones((edge_width,edge_width),np.uint8))>0)&~bg&(protect==0)
 alpha[edge]=(np.clip((255-rgb.min(2).astype(float))/70,0,1)[edge]*255).astype('uint8')
 aa=alpha.astype(float)/255;mixed=edge&(aa>0)&(aa<1)
 refined[mixed]=np.clip((refined[mixed]-255*(1-aa[mixed,None]))/aa[mixed,None],0,255)
 result=Image.fromarray(np.dstack([refined.astype('uint8'),alpha]))
 if needs_canvas:result.save(raw_target,quality=94,method=3)
 framed=frame_subject(result);framed.thumbnail((1800,1800))
 framed.save(target,quality=94,method=3)
 return {**record,'size':list(framed.size),'bytes':target.stat().st_size}
records=[]
with ThreadPoolExecutor(max_workers=4) as pool:
 for record in pool.map(prepare,[(k,v) for k,v in assets.items() if k.startswith('products/')]):
  records.append(record)
  if len(records)%30==0:print('Prepared',len(records),flush=True)
(OUT/'inventory.json').write_text(json.dumps(records,indent=2),encoding='utf8')
(OUT/'applied-rules.json').write_text(json.dumps(overrides,indent=2),encoding='utf8')
if '--no-sheets' in sys.argv:
 print('Total',len(records),flush=True)
 sys.exit(0)
for kind in ['sets','pieces','dimensions']:
 group=[r for r in records if r['kind']==kind]
 for start in range(0,len(group),30):
  sheet=Image.new('RGB',(1500,6*240),'#35241d');draw=ImageDraw.Draw(sheet)
  for n,record in enumerate(group[start:start+30]):
   thumb=Image.open(DEST/f"{record['key']}.webp").convert('RGBA');thumb.thumbnail((290,205))
   x=(n%5)*300;y=(n//5)*240
   sheet.paste(thumb,(x+(300-thumb.width)//2,y+20+(205-thumb.height)//2),thumb)
   draw.text((x+5,y+3),f"{start+n}: {record['key'][:8]}",fill='white')
   draw.text((x+5,y+224),record.get('slug','')[:38],fill='white')
  sheet.save(OUT/f'{kind}-{start//30+1}.jpg',quality=88)
print('Total',len(records),flush=True)
