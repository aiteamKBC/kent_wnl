import json
from pathlib import Path
out=Path('output/site-studio-review'); before=json.loads((out/'before.json').read_text());after=json.loads((out/'after.json').read_text())
result={'errors':after['errors'],'overflow':[],'geometry_differences':[],'protected_background_differences':[],'cutout_style_errors':[]}
for view in after['views']:
 if view['overflow']:result['overflow'].append([view['route'],view['theme'],view['width']])
 for m in view['media']:
  for i in m.get('cutouts',[]):
   if i['transform']!='none' or i['blend']!='normal' or i['fit']!='contain':result['cutout_style_errors'].append([view['route'],i])
for b in before['views']:
 a=next(v for v in after['views'] if (v['route'],v['theme'],v['width'])==(b['route'],b['theme'],b['width']))
 for x,y in zip(b['media'],a['media']):
  if x['class']==y['class'] and (x['width'],x['height'])!=(y['width'],y['height']):result['geometry_differences'].append([b['route'],b['theme'],x['class'],[x['width'],x['height']],[y['width'],y['height']]])
  if b['route'] in ['crystal','personalization'] and x['bg']!=y['bg']:result['protected_background_differences'].append([b['route'],b['theme'],x['class']])
(out/'comparison.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
