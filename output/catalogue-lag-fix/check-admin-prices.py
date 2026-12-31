import sys, os, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'runtime'))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1440,'height':1000})
 page.goto('http://127.0.0.1:8000/admin/catalog/crystalproduct/',wait_until='domcontentloaded')
 print('url',page.url)
 page.locator('button[data-mode="cards"]').click()
 print(page.locator('input[name$="-price"]').evaluate_all('(els)=>els.map(e=>({name:e.name,value:e.value,attr:e.getAttribute("value"),width:e.getBoundingClientRect().width,direction:getComputedStyle(e).direction}))'))
 page.screenshot(path=str(Path(__file__).parent/'admin-prices-before.png'),full_page=True)
 b.close()
