import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'));page=b.new_page();page.goto('http://localhost:5173/ar/personalization?product=linora-set');page.locator('.signature-preview canvas').wait_for(timeout=60000)
 print(page.evaluate("""()=>{let e=document.querySelector('.signature-preview canvas'), s=getComputedStyle(e.parentElement);return {before:getComputedStyle(e.parentElement,'::before').cssText,after:getComputedStyle(e.parentElement,'::after').background,beforeBg:getComputedStyle(e.parentElement,'::before').background,canvasBg:getComputedStyle(e).background,rect:e.parentElement.getBoundingClientRect().toJSON(),stage:e.parentElement.parentElement.getBoundingClientRect().toJSON(),minWidth:s.minWidth,minHeight:s.minHeight,blend:s.backgroundBlendMode,filter:s.filter,ancestor:e.parentElement.parentElement.outerHTML.slice(0,200),pixels:[[.1,.1],[.5,.1],[.1,.5],[.5,.9]].map(([x,y])=>[...e.getContext('2d').getImageData(x*e.width,y*e.height,1,1).data]),bg:s.background,token:s.getPropertyValue('--catalog-studio-gradient'),cls:e.parentElement.outerHTML.slice(0,400),alpha:[...e.getContext('2d').getImageData(0,0,1,1).data],sheets:[...document.styleSheets].map(s=>s.ownerNode?.getAttribute('data-vite-dev-id')).filter(x=>x?.includes('catalog-studio'))}}"""))
 page.locator('.signature-preview').screenshot(path='output/studio-background-audit/linora-after.png'); b.close()




