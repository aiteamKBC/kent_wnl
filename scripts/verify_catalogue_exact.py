import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen

OUT=Path(__file__).resolve().parents[1]/'output/catalogue-exact-audit'
plan=json.loads((OUT/'applied.json').read_text('utf8'))
baseline=json.loads((OUT/'before.json').read_text('utf8'))
sets=[p['slug'] for p in baseline['Product'] if p['is_full_set']]+['linora-set']
expected={}
for change in plan['changes']+json.loads((OUT/'linora-applied.json').read_text('utf8')):
 if change['model']=='Product':expected.setdefault(change['slug'],{}).update(change['after'])

def check(slug):
 with urlopen(f'http://localhost:5173/api/products/{slug}/?lang=ar&inline_color=1',timeout=90) as response:data=json.load(response)
 values=expected[slug]
 assert data['materials']==values['materials_ar'],slug
 assert data['description']==values['description_ar'],slug
 assert not data['care'],slug
 if 'price_egp' in values:assert float(data['price'])==float(values['price_egp']),slug
 count=sum(c['quantity'] for c in data['components'])
 assert count==data['piece_count'],(slug,count,data['piece_count'])
 return {'slug':slug,'price':data['price'],'piece_count':data['piece_count'],'component_total':count,'materials':data['materials'],'components':[{'slug':c['slug'],'name':c['name'],'quantity':c['quantity']} for c in data['components']]}

with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(check,sets))
(OUT/'api-verification.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),'utf8')
print('Verified all',len(results),'active sets against saved changes and component counts.')
