from pathlib import Path
s=Path('output/site-studio-review/verify.py').read_text('utf8').split(' cases=')[0]
s+='''
 page.goto('http://localhost:5173/ar/sets',wait_until='domcontentloaded')
 page.wait_for_selector('.kset-media')
 checks=[]
 for theme in ['light','dark']:
  page.evaluate('(theme)=>document.documentElement.dataset.theme=theme',theme)
  value=page.evaluate('''+"'''"+'''()=>{
   const root=document.createElement('div');document.getElementById('root').append(root);
   const selectors=['tile','kset-media','set-media','shop-card-media','piece-card-media','piece-types-img','set-album-stage','collection-cover-image','collection-detail-photo','collection-column-image','collection-feature-image','cart-line-image','order-v2-thumb','kcat-hero','kcat-piece-media'];
   const expected=getComputedStyle(document.documentElement).getPropertyValue('--kent-product-studio-image').trim();
   const result=selectors.map(cls=>{const el=document.createElement('div');el.className=cls;root.append(el);return {class:cls,bg:getComputedStyle(el).backgroundImage}});
   const crystal=document.createElement('div');crystal.className='tile';crystal.innerHTML='<div data-product-stage="crystal"></div>';root.append(crystal);
   const excluded=getComputedStyle(crystal).backgroundImage;
   root.remove();return {result,excluded,expected};
  }'''+"'''"+''')
  assert all('radial-gradient' in x['bg'] for x in value['result']),value
  assert value['excluded']!=value['result'][0]['bg'],value
  checks.append({'theme':theme,**value})
 (out/'selector-checks.json').write_text(json.dumps(checks,indent=2),encoding='utf8')
 print('All 15 shared media wrappers passed; crystal outer tiles excluded in both themes.',flush=True)
 b.close()
'''
Path('output/site-studio-review/selectors.py').write_text(s,encoding='utf8')
