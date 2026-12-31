import sys,os
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1280,'height':900})
 for theme in ['dark','light']:
  for route in ['','sets','products']:
   page.goto('http://localhost:5173/ar/'+route)
   page.evaluate('(theme)=>{localStorage.setItem("kent-theme",theme);document.documentElement.dataset.theme=theme}',theme)
   cards=page.locator('.catalog-reference-card')
   cards.first.wait_for(timeout=60000)
   result=cards.evaluate_all('(els)=>els.map(e=>{const s=getComputedStyle(e);return {border:s.borderTopWidth,radius:s.borderRadius,overflow:s.overflow,bg:s.backgroundColor}})')
   assert all(x['border']=='1px' and x['radius']=='12px' and x['overflow']=='hidden' and x['bg']!='rgba(0, 0, 0, 0)' for x in result),result
   page.set_viewport_size({'width':390,'height':900})
   assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
   page.set_viewport_size({'width':1280,'height':900})
   if route=='products' and theme=='dark':
    cards.first.locator('img').first.wait_for()
    page.wait_for_timeout(800)
    cards.first.screenshot(path='output/catalogue-lag-fix/piece-card-border.png')
   print(theme,route or 'home',len(result),'card borders and mobile width passed',flush=True)
 b.close()
