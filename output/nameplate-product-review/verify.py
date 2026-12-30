from playwright.sync_api import sync_playwright
from pathlib import Path
import json
out=Path('output/nameplate-product-review')
rows=json.loads((out/'sets.json').read_text(encoding='utf-8'))
with sync_playwright() as p:
 b=p.chromium.launch();page=b.new_page(viewport={'width':1440,'height':1100})
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded',timeout=60000)
 # Audit every actual personalizable set against the current component/photo.
 result=page.evaluate('''async rows=>{const {renderNameplate}=await import('/src/lib/nameplate.ts');let report=[];for(const set of rows.filter(r=>r.personalizable)){const plates=set.plates.filter(p=>p.product_type==='nameplates');if(plates.length!==1){report.push({set:set.slug,error:'ambiguous or missing plate'});continue}const component=plates[0];const plate=await fetch('/api/products/'+component.slug+'/?lang=ar').then(r=>r.json());const photo=plate.image||component.image;const src=photo?.renditions.large||photo?.src;const canvas=src?await renderNameplate('أحمد محمد','المدير التنفيذي','classic',src,src,'black',[],{plate_color:'gold'}):null;report.push({set:set.slug,plate:component.slug,src,rendered:!!canvas,width:canvas?.width,height:canvas?.height})}return report}''',rows)
 (out/'all-sets.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 print('ALL SETS',json.dumps([{'set':r['set'],'rendered':r.get('rendered',False)} for r in result]),flush=True)
 assert all(r.get('rendered') for r in result),[r for r in result if not r.get('rendered')]
 for slug in ['joooz-set','linora-set','leyenda-set']:
  page.goto('http://localhost:5173/ar/personalization?product='+slug,wait_until='domcontentloaded',timeout=60000)
  canvas=page.locator('.signature-preview canvas');canvas.wait_for(timeout=60000)
  cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
  if cookie.count():cookie.click()
  page.locator('[name=engravingName]').fill('أحمد محمد')
  page.locator('[name=engravingTitle]').fill('المدير التنفيذي')
  page.locator('.font-picker-trigger').click();page.get_by_role('option').nth(1).click()
  scale=page.locator('[name=fontScale]');scale.fill('115');scale.dispatch_event('change')
  plateField=page.locator('fieldset').filter(has=page.locator('legend',has_text='لون اللوحة'))
  plateField.get_by_role('button',name='فضي',exact=True).click()
  page.get_by_role('radio',name='نقش أسود',exact=True).check()
  page.locator('input[type=file]').first.set_input_files({'name':'test-logo.svg','mimeType':'image/svg+xml','buffer':b'<svg xmlns="http://www.w3.org/2000/svg" width="80" height="80"><circle cx="40" cy="40" r="30" fill="#222"/></svg>'})
  page.wait_for_timeout(1200)
  assert page.locator('[name=engravingName]').input_value()=='أحمد محمد'
  assert page.locator('[name=engravingTitle]').input_value()=='المدير التنفيذي'
  assert not page.locator('.signature-logo-error').count()
  for theme in ['light','dark']:
   page.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
   assert page.locator('.signature-preview .nameplate-photo').evaluate('(e)=>getComputedStyle(e).backgroundImage')=='none'
   page.locator('.signature-preview').screenshot(path=str(out/f'{slug}-{theme}.png'))
  print('PASS controls',slug,flush=True)
 page.goto('http://localhost:5173/ar/personalization',wait_until='domcontentloaded')
 page.get_by_text('اختَر طقمك لعرض لوحة الاسم الخاصة به وتخصيصها.',exact=True).wait_for(timeout=30000)
 assert page.locator('.signature-preview canvas,.signature-preview img').count()==0
 print('PASS generic entry has no lifestyle photo',flush=True)
 b.close()

