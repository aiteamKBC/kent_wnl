"""Offline matte of the exact Trust olive promo photograph; preserves original."""
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from home_studio_frame import frame_subject
ROOT=Path(__file__).resolve().parents[1]
KEY='products/reference-20261227/4834ae7ac36238db589954530c056ccd.jpg'
assets=json.loads((ROOT/'output/catalog-reference-20261227/assets.json').read_text())
rgb=np.array(Image.open(assets[KEY]['path']).convert('RGB'));h,w=rgb.shape[:2]
# Only neutral photographic ground connected to the perimeter is selected.
candidate=((rgb.min(2)>170)&(rgb.max(2).astype(int)-rgb.min(2)<22)).astype('uint8')
_,labels=cv2.connectedComponents(candidate,connectivity=8)
selected=set(np.concatenate([labels[0],labels[-1],labels[:,0],labels[:,-1]]));selected.discard(0)
# Reviewed small background opening inside the rear binder ring, above the paper.
selected.add(labels[round(328*h/1000),round(251*w/1000)]);selected.discard(0)
bg=np.isin(labels,list(selected));alpha=np.where(bg,0,255).astype('uint8');refined=rgb.astype(float)
# Retain genuine neutral contact-shadow density without its white photographic base.
alpha[bg]=np.clip(250-rgb[bg].mean(1),0,255).astype('uint8');refined[bg]=0
edge=(cv2.dilate(bg.astype('uint8'),np.ones((3,3),np.uint8))>0)&~bg
a=np.clip((255-rgb.min(2).astype(float))/70,0,1);alpha[edge]=(a[edge]*255).astype('uint8')
aa=alpha.astype(float)/255;mixed=edge&(aa>0)&(aa<1)
refined[mixed]=np.clip((refined[mixed]-255*(1-aa[mixed,None]))/aa[mixed,None],0,255)
im=Image.fromarray(np.dstack([refined.astype('uint8'),alpha]));framed=frame_subject(im)
asset=ROOT/'frontend/src/assets/product-cutouts/trust-olive-promo-4834ae7a.webp'
framed.save(asset,quality=95,method=6)
out=ROOT/'output/promo-olive-review'
for theme,color in [('light','#f2e3d2'),('dark','#35241d')]:
 canvas=Image.new('RGBA',im.size,color);canvas.alpha_composite(im);canvas.resize((1000,1000)).convert('RGB').save(out/f'matte-{theme}.jpg')
(out/'asset.json').write_text(json.dumps({'source':KEY,'original_path':assets[KEY]['path'],'asset':str(asset),'source_size':[w,h],'derivative_size':list(framed.size),'bytes':asset.stat().st_size},indent=2),encoding='utf8')
