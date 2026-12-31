import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'runtime'))
from playwright.sync_api import sync_playwright
out=Path(__file__).parent
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
 page.goto('http://localhost:5173/ar/catalogue',wait_until='domcontentloaded')
 page.locator('.pdf-book-page img').first.wait_for(timeout=60000)
 page.wait_for_function("Array.from(document.querySelectorAll('.pdf-book-page img')).every(i=>i.complete&&i.naturalWidth>0)")
 cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
 if cookie.count():cookie.click()
 page.locator('.pdf-book-desk').scroll_into_view_if_needed()
 page.wait_for_timeout(1000)
 page.locator('.pdf-book-desk').screenshot(path=str(out/'after-desktop.png'))
 page.evaluate('''()=>{const raf=window.requestAnimationFrame.bind(window);const stop=performance.now()+370;window.requestAnimationFrame=cb=>raf(t=>{if(t<stop)cb(t)});document.querySelector('.pdf-book-page.is-left').click()}''')
 page.wait_for_timeout(500)
 page.locator('.pdf-book-desk').screenshot(path=str(out/'after-turn.png'))
 b.close()
