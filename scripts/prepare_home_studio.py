"""Offline border-connected matte for reviewed, dark/brown subjects only.
Preserves subject proportions; trims only empty canvas for centered presentation.
Enclosed light surfaces are not selected. No external service or runtime processing.
Full sets use separately reviewed masks in prepare_home_sets.py.
"""
import json
from pathlib import Path
from home_studio_frame import frame_subject
import cv2
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
assets=json.loads((ROOT/'output/catalog-reference-20261227/assets.json').read_text('utf8'))
keys=['5d87488c2ace193e066b57b0c0e196fb','0d7ba3cd28da1e4d402d7c1e67a35517','c61678f63b3de5f49e66c9c8e0022482','3d110f43dc2d2a9cf88d84b6a304b59e','da78609842e3408d064ee967aa136399','b8afd86e1509a8b39b17a27c3d76f13c']
out=ROOT/'frontend/src/assets/home-studio'; out.mkdir(exist_ok=True)
sheet=Image.new('RGB',(1000,600*len(keys)), '#795641'); draw=ImageDraw.Draw(sheet)
report=[]
for i,key in enumerate(keys):
 source=Path(assets[f'products/reference-20261227/{key}.jpg']['path'])
 rgb=np.array(Image.open(source).convert('RGB'))
 # Only neutral white regions reachable from the image border qualify.
 threshold=120 if key=='c61678f63b3de5f49e66c9c8e0022482' else 175
 candidate=((rgb.min(2)>threshold)&(rgb.max(2).astype(int)-rgb.min(2)<22)).astype('uint8')
 count,labels=cv2.connectedComponents(candidate,connectivity=8)
 border=np.unique(np.concatenate([labels[0],labels[-1],labels[:,0],labels[:,-1]])); border=border[border!=0]
 bg=np.isin(labels,border); alpha=np.where(bg,0,255).astype('uint8')
 # Refine only the immediate matte edge, keeping product interiors untouched.
 edge=(cv2.dilate(bg.astype('uint8'),np.ones((3,3),np.uint8))>0)&~bg
 a=np.clip((255-rgb.min(2).astype(float))/60,0,1)
 alpha[edge]=(a[edge]*255).astype('uint8')
 refined=rgb.astype(float)
 # Neutral border-connected contact shadows become black with physical opacity,
 # rather than carrying their original white photographic ground.
 alpha[bg]=np.clip(250-rgb[bg].mean(1),0,255).astype('uint8')
 refined[bg]=0
 aa=alpha.astype(float)/255
 mixed=edge&(aa>0)&(aa<1)
 refined[mixed]=np.clip((refined[mixed]-255*(1-aa[mixed,None]))/aa[mixed,None],0,255)
 result=Image.fromarray(np.dstack([refined.astype('uint8'),alpha]))
 frame_subject(result).save(out/f'{key}.webp',quality=94,method=6)
 for col,color in enumerate(['#F2E3D2','#795641']):
  preview=Image.new('RGBA',result.size,color); preview.alpha_composite(result); preview.thumbnail((490,560)); sheet.paste(preview.convert('RGB'),(col*500,i*600+25))
 draw.text((8,i*600+5),key,fill='white')
 report.append({'original':str(source),'key':key,'derivative':str(out/f'{key}.webp'),'dimensions':list(result.size),'transparent_pixels':int((alpha==0).sum())})
sheet.save(ROOT/'output/home-studio-review/cutout-review.jpg')
(ROOT/'output/home-studio-review/image-audit.json').write_text(json.dumps(report,indent=2),encoding='utf8')
