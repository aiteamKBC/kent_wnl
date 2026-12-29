from pathlib import Path
s=Path('output/site-studio-review/verify.py').read_text('utf8').split(' cases=')[0].replace("out=ROOT/'output/site-studio-review'","out=ROOT/'output/promo-olive-review'")
s+='''
 for theme in ['light','dark']:
  page.add_init_script(f"localStorage.setItem('kent-theme','{theme}')")
  page.goto('http://localhost:5173/ar',wait_until='domcontentloaded')
  page.wait_for_selector('.kh-promo-card-photo img')
  skip=page.locator('.kh-promo-skip')
  if skip.count():skip.click()
  page.evaluate('document.fonts.ready')
  for width in ([320,390,768,1440,1920] if phase=='before' else [320,375,390,430,768,1024,1280,1440,1920]):
   page.set_viewport_size({'width':width,'height':1000})
   card=page.locator('.kh-promo-card');card.scroll_into_view_if_needed()
   page.wait_for_function("document.querySelector('.kh-promo-card-photo img')?.complete && document.querySelector('.kh-promo-card-photo img')?.naturalWidth>0")
   page.wait_for_timeout(150)
   data=card.evaluate('''+"'''"+'''el=>{const img=el.querySelector('img'),photo=el.querySelector('.kh-promo-card-photo'),css=getComputedStyle(img);return {width:el.offsetWidth,height:el.offsetHeight,background:getComputedStyle(el).backgroundImage,photoWidth:photo.offsetWidth,photoHeight:photo.offsetHeight,src:img.currentSrc,fit:css.objectFit,position:css.objectPosition,blend:css.mixBlendMode,transform:css.transform,padding:css.padding,links:[...el.querySelectorAll('a')].map(a=>a.getAttribute('href')),overflow:document.documentElement.scrollWidth>innerWidth}}'''+"'''"+''')
   report['views'].append({'viewport':width,'theme':theme,**data})
   if width in [390,1440,1920]:card.screenshot(path=str(out/f'{phase}-{width}-{theme}.png'))
   print(phase,width,theme,data['width'],data['height'],flush=True)
 (out/f'{phase}.json').write_text(json.dumps(report,indent=2),encoding='utf8');b.close()
'''
Path('output/promo-olive-review/verify.py').write_text(s,encoding='utf8')
