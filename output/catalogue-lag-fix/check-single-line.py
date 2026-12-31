import sys,os
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1440,'height':1000})
 page.goto('http://localhost:5173/ar')
 page.locator('#home-crystal .kc-reference-card h3').first.wait_for(timeout=60000)
 cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
 if cookie.count():cookie.click()
 for width in [1440,390]:
  page.set_viewport_size({'width':width,'height':1000})
  result=page.locator('.kent-home .kc-reference-card h3, .kent-home .catalog-info h3').evaluate_all('(els)=>els.map(e=>({height:e.getBoundingClientRect().height,line:parseFloat(getComputedStyle(e).lineHeight),nowrap:getComputedStyle(e).whiteSpace,full:e.title===e.textContent}))')
  assert all(x['height']<=x['line']+1 and x['nowrap']=='nowrap' and x['full'] for x in result),result
  assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
  page.locator('#home-crystal').scroll_into_view_if_needed()
  page.locator('#home-crystal').screenshot(path=f'output/catalogue-lag-fix/crystal-single-line-{width}.png')
  print(width,'single-line titles verified',len(result),flush=True)
 b.close()
