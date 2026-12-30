"""Reviewed full-set mattes. Local originals remain unmodified.
Coordinates refer to 1000x1000 inspection images; seeds select actual backdrop
pockets only. Dopa's white tissue uses a separate high-white background threshold.
"""
import json
from pathlib import Path
from home_studio_frame import frame_subject
import cv2
import numpy as np
from PIL import Image, ImageDraw
ROOT=Path(__file__).resolve().parents[1]; out=ROOT/'output/home-studio-review/round2'
assets=json.loads((ROOT/'output/catalog-reference-20261227/assets.json').read_text())
keys=['8b28eaa0fdb65686fd918aebd88522e6','640aee4bdb40f0e59a52f6d4ceb2f7b1','3072dd51fb6c86f088e223ec7738f8a1']
for key in keys:
 rgb=np.array(Image.open(assets[f'products/reference-20261227/{key}.jpg']['path']).convert('RGB'));h,w=rgb.shape[:2]
 neutral=(rgb.max(2).astype(int)-rgb.min(2)<22)
 candidate=((rgb.min(2)>170)&neutral).astype('uint8')
 if key.startswith('3072'):
  # Tissue outline: preserve its real gray/white pixels; remove only white ground.
  x0,x1,y0,y1=[int(v*w/1000) for v in [575,670,165,300]]
  candidate[y0:y1,x0:x1]=((rgb[y0:y1,x0:x1].min(2)>248)&neutral[y0:y1,x0:x1]).astype('uint8')
  # The reflective nameplate rim is product, not the photographic ground.
  protect=np.zeros((h,w),np.uint8)
  polygon=np.array([(202,630),(285,609),(402,590),(510,586),(625,593),(737,610),(830,632),(820,688),(212,691)],np.float32)
  polygon[:,0]*=w/1000;polygon[:,1]*=h/1000
  cv2.fillPoly(protect,[polygon.astype(np.int32)],1);candidate[protect>0]=0
 _,labels=cv2.connectedComponents(candidate,connectivity=8)
 selected=set(np.concatenate([labels[0],labels[-1],labels[:,0],labels[:,-1]]));selected.discard(0)
 if key.startswith('640'):
  for x,y in [(225,515),(770,514),(490,414),(711,426)]:
   label=labels[int(y*h/1000),int(x*w/1000)]
   if label: selected.add(label)
 if key.startswith('3072'):
  selected.add(labels[int(338*h/1000),int(272*w/1000)])
 selected.discard(0)
 bg=np.isin(labels,list(selected));alpha=np.where(bg,0,255).astype('uint8');refined=rgb.astype(float)
 # Retain only genuine shadow opacity in background regions; pure paper ground is clear.
 alpha[bg]=np.clip(250-rgb[bg].mean(1),0,255).astype('uint8');refined[bg]=0
 edge=(cv2.dilate(bg.astype('uint8'),np.ones((3,3),np.uint8))>0)&~bg
 a=np.clip((255-rgb.min(2).astype(float))/70,0,1)
 if key.startswith('3072'): edge[y0:y1,x0:x1]=False
 alpha[edge]=(a[edge]*255).astype('uint8')
 aa=alpha.astype(float)/255;mixed=edge&(aa>0)&(aa<1)
 refined[mixed]=np.clip((refined[mixed]-255*(1-aa[mixed,None]))/aa[mixed,None],0,255)
 im=Image.fromarray(np.dstack([refined.astype('uint8'),alpha]));frame_subject(im).save(ROOT/f'frontend/src/assets/home-studio/{key}.webp',quality=94,method=6)
 for theme,color in [('light','#f2e3d2'),('dark','#795641')]:
  canvas=Image.new('RGBA',im.size,color);canvas.alpha_composite(im);canvas.resize((1000,1000)).convert('RGB').save(out/f'{key}-{theme}.jpg')
