from pathlib import Path
import json
plan=json.loads(Path('output/catalog-reference-20261227/plan.json').read_text('utf8'))
for p in plan['products']:
 if p['slug'] in ['trust-black-set','trust-green-set','trust-set']: print(p['slug'],p.get('primary'))
