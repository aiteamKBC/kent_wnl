from pathlib import Path
s=Path('output/home-studio-review/round2/verify.py').read_text('utf8').split(" for theme in ['light','dark']:")[0]
s=s.replace("out=ROOT/'output/home-studio-review/round2'", "out=ROOT/'output/site-studio-review'").replace("phase='interaction'","phase=sys.argv[1] if len(sys.argv)>1 else 'before'")
s+='''
 cases=[('sets','/ar/sets','.kset-media'),('products','/ar/products','.catalog-product-card'),('detail','/ar/products/velora-set','.set-detail'),('catalogue','/ar/catalogue','.kcat-hero'),('crystal','/ar/crystal','.kc-card-media'),('personalization','/ar/personalization','.nameplate-photo')]
 for theme in ['light','dark']:
  page.add_init_script(f"localStorage.setItem('kent-theme','{theme}')")
  for name,url,selector in cases:
   page.goto('http://localhost:5173'+url,wait_until='domcontentloaded')
   try: page.wait_for_selector(selector,timeout=25000)
   except Exception: pass
   page.evaluate('document.fonts.ready')
   page.wait_for_timeout(700)
   for width in ([1440] if phase=='before' else [1440,390]):
    page.set_viewport_size({'width':width,'height':1000})
    page.wait_for_timeout(200)
    metrics=page.evaluate('''+"'''"+'''()=>({overflow:document.documentElement.scrollWidth>innerWidth,media:[...document.querySelectorAll('.kset-media,[data-product-stage],.set-album-stage,.tile,.kc-card-media,.nameplate-photo')].slice(0,20).map(e=>({class:e.className,stage:e.dataset.productStage,bg:getComputedStyle(e).backgroundImage,color:getComputedStyle(e).backgroundColor,width:e.offsetWidth,height:e.offsetHeight}))})'''+"'''"+''')
    report['views'].append({'route':name,'theme':theme,'width':width,**metrics})
    page.screenshot(path=str(out/f'{phase}-{name}-{width}-{theme}.png'))
    print(phase,name,width,theme,flush=True)
 (out/f'{phase}.json').write_text(json.dumps(report,indent=2),encoding='utf8');b.close()
'''
Path('output/site-studio-review/verify.py').write_text(s,encoding='utf8')
