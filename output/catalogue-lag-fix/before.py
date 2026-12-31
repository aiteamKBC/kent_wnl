import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'runtime'))
from playwright.sync_api import sync_playwright
from pathlib import Path
import json
out=Path('output/catalogue-lag-fix')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
 errors=[]
 page.on('pageerror',lambda err:errors.append(str(err)))
 page.goto('http://localhost:5173/ar/catalogue',wait_until='domcontentloaded',timeout=60000)
 page.locator('.pdf-book-page img').first.wait_for(timeout=60000)
 page.locator('.pdf-book-desk').scroll_into_view_if_needed()
 page.wait_for_function("Array.from(document.querySelectorAll('.pdf-book-page img')).every(i=>i.complete&&i.naturalWidth>0)")
 page.screenshot(path=str(out/'before-desktop.png'),full_page=True)
 print(page.locator('.pdf-book-desk').evaluate('''e=>({rect:e.getBoundingClientRect().toJSON(), binding:document.querySelector('.pdf-book-binding').getBoundingClientRect().toJSON(),page:document.querySelector('.pdf-book-page').getBoundingClientRect().toJSON(),direction:getComputedStyle(e).direction})'''))
 page.evaluate('''()=>{window.metrics={frames:[],events:[],start:performance.now()};let prev=performance.now();let end=prev+1800;function tick(t){window.metrics.frames.push(t-prev);prev=t;if(t<end)requestAnimationFrame(tick)}requestAnimationFrame(tick);document.querySelector('.pdf-book').addEventListener('animationstart',e=>{if(e.target.classList.contains('pdf-book-leaf'))window.metrics.events.push(['start',performance.now()-window.metrics.start])});document.querySelector('.pdf-book').addEventListener('animationend',e=>{if(e.target.classList.contains('pdf-book-leaf'))window.metrics.events.push(['end',performance.now()-window.metrics.start])});}''')
 page.locator('.pdf-book-page.is-left').click()
 page.wait_for_timeout(230)
 page.locator('.pdf-book-desk').screenshot(path=str(out/'before-turn.png'))
 page.wait_for_timeout(1700)
 metrics=page.evaluate('window.metrics')
 metrics['page']=page.locator('.pdf-book-toolbar select').input_value();metrics['errors']=errors
 (out/'before-metrics.json').write_text(json.dumps(metrics,indent=2))
 print(json.dumps(metrics))
 b.close()
