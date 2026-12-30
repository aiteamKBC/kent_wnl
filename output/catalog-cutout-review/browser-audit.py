import asyncio,json,re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
ROOT=Path.cwd();OUT=ROOT/'output/catalog-cutout-review'
assets=json.loads((ROOT/'output/catalog-reference-20261227/assets.json').read_text('utf8'))
products=json.loads((OUT/'live-products.json').read_text('utf8'))
details={x['slug']:x for x in json.loads((OUT/'live-details.json').read_text('utf8'))}
report={'views':[],'errors':[],'notes':['Read-only live API. Unavailable remote photos served from identical local originals for QA only.']}
async def run():
 async with async_playwright() as p:
  browser=await p.chromium.launch()
  async def worker(theme):
   ctx=await browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce')
   await ctx.add_init_script(f"localStorage.setItem('kent-theme','{theme}')")
   await ctx.add_cookies([{'name':'consent','value':'necessary','url':'http://localhost:5173'}])
   async def asset(route):
    path=urlsplit(route.request.url).path;match=re.search(r'(products/reference-20261227/[a-f0-9]+)',path)
    if match and (entry:=assets.get(match[1]+'.jpg')):await route.fulfill(path=entry['path'],content_type='image/jpeg');return
    for bucket in ['kent-assets/','kent-public/']:
     if bucket in path:
      file=ROOT/'frontend/public'/path.split(bucket,1)[1]
      if file.is_file():await route.fulfill(path=str(file));return
    await route.continue_()
   async def api(route):
    match=re.search(r'/api/products/([^/?]+)/',route.request.url)
    if route.request.method=='GET' and match and match[1] in details:
     await route.fulfill(json=details[match[1]])
    elif route.request.method=='GET':await route.continue_()
    else:await route.abort()
   await ctx.route('https://**supabase.co/**',asset);await ctx.route('**/api/**',api)
   page=await ctx.new_page();page.on('pageerror',lambda e:report['errors'].append(str(e)))
   paths=['','sets','products','office-setup','collections','catalogue','personalization','cart','checkout','orders','about','contact','corporate','showroom','crystal','legal/privacy','legal/terms','legal/shipping-returns']
   paths = ['products/'+x['slug'] for x in products]+paths
   for n,path in enumerate(paths):
    print(theme,n,path,flush=True)
    try:
     url='http://localhost:5173/ar'+('/'+path if path else '')
     if n==0:await page.goto(url,wait_until='domcontentloaded')
     else:
      await page.evaluate("url=>{history.pushState({},'',url);dispatchEvent(new PopStateEvent('popstate'))}",url)
      await page.wait_for_timeout(250)
     await page.wait_for_selector('#main')
     if path.startswith('products/'):
      await page.wait_for_function("name=>document.querySelector('#main h1')?.textContent.includes(name)",arg=details[path.split('/')[-1]].get('card_title') or details[path.split('/')[-1]]['name'],timeout=10000)
      await page.wait_for_selector('#main img',timeout=20000)
     elif path in ['sets','products','office-setup','collections','catalogue','personalization','']:
      await page.wait_for_selector('#main img',timeout=20000)
     else:await page.wait_for_timeout(400)
     await page.evaluate("document.querySelectorAll('#main img').forEach(i=>i.loading='eager')")
     await page.wait_for_function("[...document.querySelectorAll('#main img[data-studio-cutout]')].every(i=>i.complete && i.naturalWidth>0)",timeout=20000)
     await page.wait_for_timeout(100)
     data=await page.evaluate('''()=>({overflow:document.documentElement.scrollWidth>innerWidth,cutouts:document.querySelectorAll('img[data-studio-cutout],img[data-home-cutout]').length,opaque:[...document.querySelectorAll('img')].filter(i=>/products\\/reference-20261227/.test(i.currentSrc||i.src)).map(i=>i.currentSrc||i.src),broken:[...document.querySelectorAll('img[data-studio-cutout],img[data-home-cutout]')].filter(i=>i.complete&&!i.naturalWidth).map(i=>i.src)})''')
     report['views'].append({'theme':theme,'route':path,**data})
     if path in ['sets','products/trust-black-set','products/lilac-brown-clock-set','products/leyenda-oval-set','products/silver-pen-holder','products/velora-nameplate','products/trust-black-document-tray']:
      await page.screenshot(path=str(OUT/f"browser-{path.replace('/','-')}-{theme}.png"),full_page=True,animations='disabled',timeout=5000)
      await page.set_viewport_size({'width':390,'height':844});await page.screenshot(path=str(OUT/f"browser-{path.replace('/','-')}-mobile-{theme}.png"),full_page=True,animations='disabled',timeout=5000)
      await page.set_viewport_size({'width':1440,'height':1000})
    except Exception as e:report['errors'].append({'theme':theme,'route':path,'error':str(e)[:250]})
    if n%1==0:
     print(theme,n,len(paths),flush=True);(OUT/'browser-audit.json').write_text(json.dumps(report,indent=2))
   await ctx.close()
  await asyncio.gather(worker('dark'),worker('light'))
  await browser.close()
 (OUT/'browser-audit.json').write_text(json.dumps(report,indent=2));print('Finished',len(report['views']),'views',len(report['errors']),'errors',flush=True)
asyncio.run(run())
