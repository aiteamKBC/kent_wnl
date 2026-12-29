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
   for lang in ['ar']:
    ctx=await b.new_context(viewport={'width':1440,'height':1000},reduced_motion='no-preference')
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
    await page.goto('http://localhost:5173/ar',wait_until='domcontentloaded')
    await page.wait_for_selector('.kh-set .kh-champagne');await page.wait_for_timeout(1500)
    card=page.locator('.kh-set').first
    await card.evaluate("e=>window.scrollTo(0,e.getBoundingClientRect().top+scrollY-140)")
    for role,sel in [('primary','.kh-champagne'),('secondary','.kh-outline')]:
     el=card.locator(sel);initial=await el.bounding_box();await el.hover();await page.wait_for_timeout(220)
     report['views'].append({'theme':theme,'role':role,'hover':await el.evaluate("e=>({bg:getComputedStyle(e).background,color:getComputedStyle(e).color,href:e.href})"),'size_unchanged':initial==await el.bounding_box()})
     await card.screenshot(path=str(OUT/f'hover-{role}-{theme}.png'))
    await page.keyboard.press('Tab')
    await card.locator('.kh-champagne').focus()
    report['views'].append({'theme':theme,'focus':await card.locator('.kh-champagne').evaluate("e=>({visible:e.matches(':focus-visible'),outline:getComputedStyle(e).outline})")})
    sw=card.locator('button.kh-swatch').first
    if await sw.count():
     await sw.click();pressed=await sw.get_attribute('aria-pressed');await page.locator('.site-theme-toggle').click()
     report['views'].append({'theme':theme,'swatch_selected':pressed,'selected_after_toggle':await sw.get_attribute('aria-pressed'),'theme_after_toggle':await page.locator('html').get_attribute('data-theme')})
     await page.locator('.site-theme-toggle').click()
    target=await card.locator('.kh-champagne').get_attribute('href');await card.locator('.kh-champagne').click();await page.wait_for_timeout(900)
    report['views'].append({'theme':theme,'navigation_target':target,'navigation_actual':page.url})
    await ctx.close()
  await b.close()
 (OUT/'interactions.json').write_text(json.dumps(report,indent=2))
 print(json.dumps(report),flush=True)
asyncio.run(run())
