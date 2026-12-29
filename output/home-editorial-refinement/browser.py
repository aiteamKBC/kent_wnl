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
    await page.goto(f'http://localhost:5173/{lang}',wait_until='domcontentloaded')
    await page.wait_for_selector('.kh-crystal-grid');await page.wait_for_selector('.kh-categories img');await page.wait_for_timeout(1800)
    await page.evaluate("document.querySelectorAll('#main img').forEach(i=>i.loading='eager')")
    for sel in ['.kh-hero-skip','.kh-promo-skip']:
     if await page.locator(sel).count():await page.locator(sel).click()
    for width in [320,390,768,1024,1440,1920]:
     await page.set_viewport_size({'width':width,'height':1000});await page.wait_for_timeout(150)
     report['views'].append({'theme':theme,'lang':lang,'width':width,'overflow':await page.evaluate('document.documentElement.scrollWidth>innerWidth'),'category_width':await page.locator('.kh-categories').evaluate('e=>e.getBoundingClientRect().width'),'actions':await page.locator('.kh-set-actions').evaluate_all('(rows)=>rows.map(e=>e.querySelectorAll("a").length)')})
     if lang=='ar' and width in [390,1440]:
      await page.evaluate('window.scrollTo(0,0)');await page.wait_for_timeout(300);await page.screenshot(path=str(OUT/f'home-{theme}-{width}.png'),full_page=True,animations='disabled')
    # Every multi-colour home card previews in place and points to that selected product.
    for card in await page.locator('.kh-set').all():
     swatches=card.locator('button.kh-swatch')
     if await swatches.count()<2:continue
     before=await card.locator('img').get_attribute('src');url=page.url
     await card.locator('button.kh-swatch[aria-pressed=false]').first.click();await page.wait_for_timeout(1500)
     after=await card.locator('img').get_attribute('src')
     report['views'].append({'theme':theme,'lang':lang,'swatch_changed_image':before!=after,'stayed_on_page':page.url==url,'href':await card.locator('.kh-set-actions a').get_attribute('href')})
    await ctx.close()
  await b.close()
 (OUT/'browser.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
asyncio.run(run())

