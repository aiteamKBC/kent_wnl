import json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
out=Path('output/promo-olive-review');before=json.loads((out/'before.json').read_text());after=json.loads((out/'after.json').read_text());asset=json.loads((out/'asset.json').read_text());sources=json.loads(Path('output/catalog-reference-20261227/assets.json').read_text())
for b in before['views']:
 a=next(v for v in after['views'] if (v['viewport'],v['theme'])==(b['viewport'],b['theme']))
 for field in ['width','height','photoWidth','photoHeight','background','links']:assert a[field]==b[field],(field,b,a)
assert not after['errors']
assert all(not v['overflow'] and v['fit']=='contain' and v['position']=='50% 50%' and v['blend']=='normal' and 'trust-olive-promo' in v['src'] for v in after['views'])
im=Image.open(asset['asset']).convert('RGBA');alpha=np.array(im)[:,:,3];ys,xs=np.where(alpha>128)
assert all(alpha[y,x]==0 for y,x in [(0,0),(0,-1),(-1,0),(-1,-1)])
assert xs.min()>0 and ys.min()>0 and xs.max()<im.width-1 and ys.max()<im.height-1
assert hashlib.sha256(Path(asset['original_path']).read_bytes()).hexdigest()==sources[asset['source']]['sha256']
summary={'views_passed':len(after['views']),'matched_baselines':len(before['views']),'card_geometry_and_background_unchanged':True,'links_unchanged':True,'transparent_corners':True,'subject_not_touching_canvas_edges':True,'original_hash_unchanged':True,'errors':after['errors']}
(out/'verification.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
