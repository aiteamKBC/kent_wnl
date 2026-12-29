from pathlib import Path
s=Path('output/site-studio-review/check_media_styles.py').read_text('utf8').split(" page.goto(")[0]
s+='''
 line={'key':'studio-qa','slug':'velora-desk-pad','name':'QA local product','collection':'Velora','finish':None,'image':'/products/reference-20261227/5d87488c2ace193e066b57b0c0e196fb.jpg','unitPrice':100,'qty':1,'purchasable':True}
 fixture=json.dumps({'state':{'lines':[line]},'version':0})
 context.add_init_script('localStorage.setItem("kent-cart",'+json.dumps(fixture)+')')
 for theme in ['light','dark']:
  page.add_init_script(f"localStorage.setItem('kent-theme','{theme}')")
  for name,url,selector in [('cart','/ar/cart','.cart-line-image'),('checkout','/ar/checkout','.checkout-items .tile')]:
   page.goto('http://localhost:5173'+url,wait_until='domcontentloaded')
   page.wait_for_selector(selector,timeout=30000)
   page.wait_for_function("document.querySelector('img[data-studio-cutout]')?.naturalWidth>0")
   style=page.locator(selector).first.evaluate('(el)=>({background:getComputedStyle(el).backgroundImage,width:el.offsetWidth,height:el.offsetHeight})')
   assert 'radial-gradient' in style['background'],style
   report['views'].append({'route':name,'theme':theme,**style})
   page.screenshot(path=str(out/f'after-{name}-{theme}.png'))
 (out/'commerce.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print('Isolated local cart and checkout media passed; no submissions.',flush=True)
 b.close()
'''
Path('output/site-studio-review/commerce_check.py').write_text(s,encoding='utf8')
