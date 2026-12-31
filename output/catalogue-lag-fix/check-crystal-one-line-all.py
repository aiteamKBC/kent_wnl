import sys,os
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1280,'height':900})
 for route in ['','crystal']:
  page.goto('http://localhost:5173/ar/'+route)
  page.locator('.kc-reference-card h3').first.wait_for(timeout=60000)
  for width in [1280,390]:
   page.set_viewport_size({'width':width,'height':900})
   rows=page.locator('.kc-reference-card h3').evaluate_all('(els)=>els.map(e=>({height:e.getBoundingClientRect().height,line:parseFloat(getComputedStyle(e).lineHeight),nowrap:getComputedStyle(e).whiteSpace}))')
   assert all(x['height']<=x['line']+1 and x['nowrap']=='nowrap' for x in rows),rows
   assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
   print(route or 'home',width,'one line:',len(rows),flush=True)
 b.close()
