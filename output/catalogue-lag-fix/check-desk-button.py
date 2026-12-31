import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1440,'height':1000});page.goto('http://localhost:5173/ar/products/linora-set')
 page.locator('.set-detail-3d').wait_for(timeout=60000);page.locator('.set-detail-3d').click();button=page.locator('.set-detail-desk-preview');button.wait_for()
 assert button.is_disabled()
 assert button.locator('..').get_by_role('status').is_visible()
 print(json.dumps({'visible':button.is_visible(),'disabled':button.is_disabled(),'status':button.locator('..').get_by_role('status').inner_text()},ensure_ascii=False))
 button.locator('..').screenshot(path='output/set-actions/desk-button-status.png')
 b.close()
