import json
from pathlib import Path
from PIL import Image,ImageChops
out=Path('output/home-studio-review'); before=json.loads((out/'before.json').read_text()); after=json.loads((out/'after.json').read_text())
print('Errors',after['errors'])
for v in after['views']:
 if any(not i['loaded'] for i in v['images']):print('Pending image',v['width'],v['theme'],[i['src'] for i in v['images'] if not i['loaded']])
checks=[]
for b in before['views']:
 a=next(a for a in after['views'] if (a['width'],a['theme'])==(b['width'],b['theme']))
 checks.append({'width':a['width'],'theme':a['theme'],'section_geometry_equal':[(x['key'],x['width']==y['width'] and x['height']==y['height']) for x,y in zip(a['sections'],b['sections'])]})
for theme in ['light','dark']:
 for key in ['hero','signature','crystal']:
  b=Image.open(out/f'before-{key}-{theme}.png').convert('RGB');a=Image.open(out/f'after-{key}-{theme}.png').convert('RGB')
  checks.append({'theme':theme,'section':key,'same_dimensions':b.size==a.size,'pixel_identical':b.size==a.size and ImageChops.difference(a,b).getbbox() is None})
print(json.dumps(checks,indent=2)); (out/'comparisons.json').write_text(json.dumps(checks,indent=2))
