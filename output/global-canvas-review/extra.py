from pathlib import Path
source=Path('output/global-canvas-review/check.py').read_text('utf8')
prefix=source.split("  page.goto('http://localhost:5173/ar'")[0]
body='''  page.goto('http://localhost:5173/',wait_until='domcontentloaded')
  page.wait_for_selector('.kh-service-band')
  result={'theme':theme,'root_redirect':page.url}
  button=page.locator('.faq-v2 button').first
  button.click()
  result['faq_expanded']=button.get_attribute('aria-expanded')=='true'
  result['canvas_after_expansion']=page.locator('#main').evaluate('e=>({height:e.offsetHeight,base:getComputedStyle(e).backgroundColor,overflow:document.documentElement.scrollWidth>innerWidth})')
  home_url=page.url
  page.locator('.kh-hero-browse').click()
  page.wait_for_url('**/sets',wait_until='domcontentloaded')
  page.go_back(wait_until='domcontentloaded');page.wait_for_url(home_url,wait_until='domcontentloaded')
  page.go_forward(wait_until='domcontentloaded');page.wait_for_url('**/sets',wait_until='domcontentloaded')
  result['back_forward']=True
  page.goto('http://localhost:5173/zz/unknown',wait_until='domcontentloaded')
  page.wait_for_selector('.not-found-code')
  result['invalid_language_fallback']=page.evaluate('getComputedStyle(document.body).backgroundColor')
  report['views'].append(result)
  ctx.close()
 browser.close()
(OUT/'extra.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps(report,indent=2))
'''
exec(compile(prefix+body,'extra-context','exec'))
