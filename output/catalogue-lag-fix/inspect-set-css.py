import sys,os
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':390,'height':1000})
 page.goto('http://localhost:5173/ar/products/linora-set')
 page.locator('.piece-card').first.wait_for()
 print(page.evaluate('''()=>({styles:[...document.querySelectorAll('style')].filter(x=>x.textContent.includes('set-reference')).map(x=>({id:x.getAttribute('data-vite-dev-id'),length:x.textContent.length,start:x.textContent.slice(0,120)})),thumb:getComputedStyle(document.querySelector('.set-reference-thumbnails')).display,root:document.querySelector('.set-reference').className})'''))
 r=page.request.get('http://localhost:5173/src/styles/set-detail-reference.css')
 print(r.status,r.text()[:400])
 page.evaluate("localStorage.setItem('kent-theme','light')")
 page.reload()
 page.locator('.piece-card').first.wait_for()
 page.evaluate('scrollTo(0,0)')
 page.wait_for_timeout(1200)
 print(page.evaluate("()=>({border:getComputedStyle(document.querySelector('.piece-card')).border,theme:document.documentElement.dataset.theme})"))
 page.screenshot(path='output/catalogue-lag-fix/set-layout-light.png',full_page=True)
 b.close()
