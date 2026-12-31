import sys,os
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1280,'height':900})
 page.goto('http://localhost:5173/ar/sets')
 page.locator('.catalog-info-colors button').first.wait_for(timeout=60000)
 for width in [1280,390]:
  page.set_viewport_size({'width':width,'height':900})
  gaps=page.locator('.catalog-info').evaluate_all('''els=>els.map(e=>{const buttons=[...e.querySelectorAll('.catalog-info-colors button')];return buttons.length ? e.querySelector('.catalog-info-link').getBoundingClientRect().top-Math.max(...buttons.map(b=>b.getBoundingClientRect().bottom)):null}).filter(x=>x!==null)''')
  assert min(gaps)>=14,gaps
  assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
  print(width,'color-to-divider gaps',gaps,flush=True)
 b.close()
