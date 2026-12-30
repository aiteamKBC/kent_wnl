import json,sys,re,asyncio
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
ROOT=Path.cwd();OUT=ROOT/'output/card-style-review';phase=sys.argv[1]
assets=json.loads((ROOT/'output/catalog-reference-20261227/assets.json').read_text('utf8'))
cards='.kh-set,.kh-piece,.kh-categories>li>a,.kset-card:not(.kset-slot),.catalog-product-card,.piece-card,.kc-card:not(.kc-empty-slot),.office-set-card,a:has(>img[data-product-studio])'
protected='#main,.site-header,.kh-hero,.kh-service-band,.kh-promo-card,.kh-signature,.kh-catalogue,.kh-materials,.kh-help,footer'
media='.kh-set-media,.kh-piece-media,.kh-categories>li>a,.kset-media,.catalog-product-card .tile,.piece-card-media,.kc-card-media'
report={'views':[],'errors':[],'notes':['Read-only API requests. Unavailable remote images served from their identical local files in QA only.']}
async def run():
 async with async_playwright() as p:
  b=await p.chromium.launch()
  for theme in ['light','dark']:
   for lang in ['ar','en']:
    ctx=await b.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce')
    await ctx.add_init_script(f"localStorage.setItem('kent-theme','{theme}')")
    await ctx.add_cookies([{'name':'consent','value':'necessary','url':'http://localhost:5173'}])
    async def asset(route):
     path=urlsplit(route.request.url).path;m=re.search(r'(products/reference-20261227/[a-f0-9]+)',path)
     if m and (entry:=assets.get(m[1]+'.jpg')):await route.fulfill(path=entry['path'],content_type='image/jpeg');return
     for bucket in ['kent-assets/','kent-public/']:
      if bucket in path:
       file=ROOT/'frontend/public'/path.split(bucket,1)[1]
       if file.is_file():await route.fulfill(path=str(file));return
     await route.continue_()
    async def api(route):
     if route.request.method=='GET':await route.continue_()
     else:await route.abort()
    await ctx.route('https://**supabase.co/**',asset);await ctx.route('**/api/**',api)
    page=await ctx.new_page();page.on('pageerror',lambda e:report['errors'].append(str(e)))
    for path in ['','sets','products','crystal','products/trust-black-set','office-setup']:
     await page.goto(f'http://localhost:5173/{lang}'+('/'+path if path else ''),wait_until='domcontentloaded')
     await page.wait_for_selector(cards,timeout=30000)
     if path=='':
      await page.wait_for_selector('.kh-piece');await page.wait_for_selector('.kc-card');await page.wait_for_selector('.kh-categories img')
     await page.evaluate("document.querySelectorAll('#main img').forEach(i=>i.loading='eager')")
     await page.wait_for_timeout(1800)
     if await page.locator('.kh-promo-skip').count():await page.locator('.kh-promo-skip').click()
     for width in [320,375,390,430,768,1024,1280,1440,1920]:
      await page.set_viewport_size({'width':width,'height':1000});await page.wait_for_timeout(80)
      data=await page.evaluate('''({cards,protected,media})=>{
       const rect=e=>({w:e.getBoundingClientRect().width,h:e.getBoundingClientRect().height});
       const style=e=>{const s=getComputedStyle(e);return {bg:s.background,border:s.border,shadow:s.boxShadow,padding:s.padding,radius:s.borderRadius}};
       return {overflow:document.documentElement.scrollWidth>innerWidth,cards:[...document.querySelectorAll(cards)].map(e=>({cls:e.className,...rect(e),...style(e),buttons:[...e.querySelectorAll('.kh-button,.kh-text-link,.kset-btn,.k-btn,.kc-details-link')].map(i=>({text:i.textContent,...rect(i)}))})),protected:[...document.querySelectorAll(protected)].map(e=>({cls:e.className,...style(e)})),media:[...document.querySelectorAll(media)].map(e=>({cls:e.className,...rect(e),...style(e)})),images:[...document.querySelectorAll('#main img')].map(i=>{const s=getComputedStyle(i);return {src:i.getAttribute('src'),...rect(i),fit:s.objectFit,pos:s.objectPosition,padding:s.padding,filter:s.filter,blend:s.mixBlendMode,transform:s.transform}}),swatches:[...document.querySelectorAll('.kh-swatch,.kset-color,[role=group] button[style]')].map(e=>getComputedStyle(e).background)}
      }''',{'cards':cards,'protected':protected,'media':media})
      report['views'].append({'theme':theme,'lang':lang,'route':path,'width':width,**data})
      if lang=='ar' and width in [390,1440] and path in ['','products','sets','crystal']:
       await page.screenshot(path=str(OUT/f'{phase}-{path or "home"}-{width}-{theme}.png'),full_page=True,animations='disabled')
      if phase=='after' and lang=='ar' and width==1440 and path=='':
       for name,sel in [('sets','.kh-set'),('categories','.kh-categories'),('pieces','#home-pieces .kh-grid'),('crystal','.kh-crystal-grid')]:
        await page.locator(sel).first.screenshot(path=str(OUT/f'closeup-{name}-{theme}.png'),animations='disabled')
     print(phase,theme,lang,path or 'home','complete',flush=True)
     (OUT/f'{phase}.json').write_text(json.dumps(report,indent=2))
    await ctx.close()
  await b.close()
asyncio.run(run())
