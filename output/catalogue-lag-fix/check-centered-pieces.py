import sys,os
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1440,'height':1000})
 page.goto('http://localhost:5173/ar')
 page.locator('#home-pieces .catalog-reference-card').first.wait_for(timeout=60000)
 for width in [1440,1280,390]:
  page.set_viewport_size({'width':width,'height':1000})
  result=page.evaluate('''()=>{const grid=document.querySelector('#home-pieces .kh-grid').getBoundingClientRect();const cards=[...document.querySelectorAll('#home-pieces .catalog-reference-card')].map(x=>x.getBoundingClientRect());return {offset:Math.abs((Math.min(...cards.map(x=>x.left))+Math.max(...cards.map(x=>x.right)))/2-(grid.left+grid.right)/2),overflow:document.documentElement.scrollWidth>innerWidth}}''')
  assert result['offset']<2 and not result['overflow'],result
  print(width,result,flush=True)
 b.close()
