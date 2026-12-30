from pathlib import Path
p=Path('output/home-studio-review/verify.py')
s=p.read_text('utf8'); prefix=s.split(" for theme in ['light','dark']:")[0]
prefix=prefix.replace("phase=sys.argv[1] if len(sys.argv)>1 else 'before'","phase='interaction'")
prefix += '''
 context.add_cookies([{'name':'consent','value':'necessary','url':'http://localhost:5173'}])
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded')
 page.wait_for_selector('.kh-set-media img')
 page.locator('[data-home-section="categories"]').scroll_into_view_if_needed()
 page.wait_for_function("[...document.querySelectorAll('[data-home-cutout]')].every(i=>i.complete&&i.naturalWidth)")
 api=[]
 page.on('request',lambda req:api.append(req.url) if '/api/' in req.url else None)
 for n in range(4):
  page.locator('.site-theme-toggle').evaluate('(button)=>button.click()')
  page.wait_for_timeout(150)
  assert page.evaluate("localStorage.getItem('kent-theme')===document.documentElement.dataset.theme")
 report['theme_toggles']=4; report['theme_api_requests']=api.copy()
 chosen=page.evaluate("localStorage.getItem('kent-theme')")
 page.reload(wait_until='domcontentloaded')
 assert page.locator('html').get_attribute('data-theme')==chosen
 report['theme_persisted']=True
 page.wait_for_selector('.kh-set-media img')
 swatch=page.locator('.kh-swatch[aria-pressed]').first
 if swatch.count():
  swatch.click(); assert swatch.get_attribute('aria-pressed')=='true'
 report['product_links']=page.locator('.kh-set-media,.kh-piece > a:first-child,.kh-categories a').evaluate_all('(links)=>links.every(a=>a.getAttribute("href")?.startsWith("/ar/"))')
 media=page.locator('.kh-piece-media').first
 media.hover(); report['hover_visible']=media.locator('img').is_visible()
 # Reject a new derivative request: verify one fallback to the existing source.
 page.route('**/src/assets/home-studio/*.webp',lambda route:route.abort())
 page.reload(wait_until='domcontentloaded')
 page.locator('[data-home-section="categories"]').scroll_into_view_if_needed()
 page.wait_for_function("document.querySelectorAll('[data-home-section=categories] img').length===6 && [...document.querySelectorAll('[data-home-section=categories] img')].every(i=>!i.hasAttribute('data-home-cutout')&&i.complete&&i.naturalWidth)")
 report['derivative_fallback']=True
 (out/'interaction.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report),flush=True)
 b.close()
'''
Path('output/home-studio-review/interactions.py').write_text(prefix,encoding='utf8')
