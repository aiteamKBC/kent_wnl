import json,sys,re,asyncio
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
ROOT=Path.cwd();OUT=ROOT/'output/home-editorial-refinement';phase=sys.argv[1]
assets=json.loads((ROOT/'output/catalog-reference-20261227/assets.json').read_text('utf8'))
cards='.kh-set,.kh-piece,.kh-categories>li>a,.kset-card:not(.kset-slot),.catalog-product-card,.piece-card,.kc-card:not(.kc-empty-slot),.office-set-card,a:has(>img[data-product-studio])'
protected='#main,.site-header,.kh-hero,.kh-service-band,.kh-promo-card,.kh-signature,.kh-catalogue,.kh-materials,.kh-help,footer'
media='.kh-set-media,.kh-piece-media,.kh-categories>li>a,.kset-media,.catalog-product-card .tile,.piece-card-media,.kc-card-media'
report={'views':[],'errors':[],'notes':['Read-only API requests. Unavailable remote images served from their identical local files in QA only.']}
async def run():
 async with async_playwright() as p:
  b=await p.chromium.launch()
  for theme in ['dark']:
   for lang in ['ar']:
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
    await page.goto(f'http://localhost:5173/{lang}',wait_until='domcontentloaded')
    await page.wait_for_selector('.kh-crystal-grid');await page.wait_for_selector('.kh-categories img');await page.wait_for_timeout(1800)
    await page.evaluate("document.querySelectorAll('#main img').forEach(i=>i.loading='eager')")
    for sel in ['.kh-hero-skip']:
     if await page.locator(sel).count():await page.locator(sel).click()
    if not await page.locator('.kh-promo-video').count():await page.locator('.kh-promo-card-replay').click()
    await page.locator('.kh-promos').scroll_into_view_if_needed()
    await page.wait_for_timeout(800)
    print(await page.locator('.kh-promos').evaluate("e=>({background:getComputedStyle(e).backgroundColor,children:[...e.children].map(x=>({class:x.className,w:x.getBoundingClientRect().width,h:x.getBoundingClientRect().height})),video:{fit:getComputedStyle(e.querySelector('video')).objectFit,paused:e.querySelector('video').paused,time:e.querySelector('video').currentTime}})"),flush=True)
    await page.locator('.kh-promos').screenshot(path=str(OUT/'promo-equal.png'))
    await ctx.close()
  await b.close()
 (OUT/'style-check.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
asyncio.run(run())

