import json
from pathlib import Path
p=Path('output/home-studio-review');b=json.loads((p/'before.json').read_text());a=json.loads((p/'after.json').read_text())
for v in b['views']:
 w=next(x for x in a['views'] if (x['width'],x['theme'])==(v['width'],v['theme']))
 print(v['width'],v['theme'],[(x['key'],x['height'],y['height']) for x,y in zip(v['sections'],w['sections']) if x['height']!=y['height']])
