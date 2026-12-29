from pathlib import Path
source=Path('output/global-canvas-review/check.py').read_text('utf8')
prefix=source.split("  page.goto('http://localhost:5173/ar'")[0].replace("OUT=ROOT/'output/global-canvas-review'","OUT=ROOT/'output/category-caption-review'")
body='''  for lang in ['ar','en']:
   page.goto('http://localhost:5173/'+lang,wait_until='domcontentloaded')
   page.wait_for_selector('.kh-category-caption strong');page.evaluate('document.fonts.ready')
   for width in [320,375,390,430,768,1024,1280,1440,1920]:
    page.set_viewport_size({'width':width,'height':1000})
    page.wait_for_timeout(100)
    data=page.locator('.kh-category-caption').evaluate_all("els=>els.map(e=>{const t=e.querySelector('strong'),r=document.createRange();r.selectNodeContents(t);return {text:t.textContent,height:e.offsetHeight,font:getComputedStyle(t).fontSize,overflow:t.scrollWidth>t.clientWidth,lineCount:r.getClientRects().length,imageHeight:e.previousElementSibling?.offsetHeight}})")
    report['views'].append({'lang':lang,'theme':theme,'width':width,'captions':data})
    if lang=='ar' and width in [390,1440,1920]:page.locator('.kh-categories').screenshot(path=str(OUT/f'{theme}-{width}.png'))
   print(theme,lang,'checked',flush=True)
  ctx.close()
 browser.close()
(OUT/'results.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps([v for v in report['views'] if any(c['overflow'] or c['lineCount']!=1 for c in v['captions'])],indent=2))
'''
exec(compile(prefix+body,'caption-check','exec'))
