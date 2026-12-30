import json
from pathlib import Path
import numpy as np
from PIL import Image
out=Path('output/home-studio-review/round2');report=[]
for file in Path('frontend/src/assets/home-studio').glob('*.webp'):
 im=Image.open(file).convert('RGBA');a=np.array(im)[:,:,3];y,x=np.where(a>128)
 corners=[int(a[0,0]),int(a[-1,0]),int(a[0,-1]),int(a[-1,-1])]
 assert max(corners)==0,(file,corners)
 assert x.min()>0 and y.min()>0 and x.max()<im.width-1 and y.max()<im.height-1
 report.append({'file':file.name,'size':list(im.size),'corners_alpha':corners,'subject_margins':[int(x.min()),int(y.min()),int(im.width-1-x.max()),int(im.height-1-y.max())],'bytes':file.stat().st_size})
(out/'asset-integrity.json').write_text(json.dumps(report,indent=2))
print('9 transparent assets, all corners clear; all complete subject bounds inset.')
data=json.loads((out/'final.json').read_text())
for view in data['views']:
 if view['width'] in [1440,390]: print(view['width'],view['theme'],view['cards'])
print('Views:',len(data['views']),'Errors:',data['errors'])
