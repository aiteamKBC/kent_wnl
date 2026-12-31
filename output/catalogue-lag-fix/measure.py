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
 page.wait_for_timeout(1500)
 results=[]
 for side in ['left','right','left']:
  result=page.evaluate('''side=>new Promise(resolve=>{const frames=[];const events=[];const start=performance.now();let prev=start;const book=document.querySelector('.pdf-book');const record=e=>{if(e.target.classList.contains('pdf-book-leaf'))events.push([e.type,performance.now()-start])};book.addEventListener('animationstart',record);book.addEventListener('animationend',record);function tick(t){frames.push(t-prev);prev=t;if(t-start<1500)requestAnimationFrame(tick);else{book.removeEventListener('animationstart',record);book.removeEventListener('animationend',record);resolve({frames,events,page:document.querySelector('.pdf-book-toolbar select').value})}}requestAnimationFrame(tick);book.querySelector('.is-'+side).click();})''',side)
  results.append(result)
 (out/'baseline.json').write_text(json.dumps(results,indent=2))
 print(json.dumps([{'events':r['events'],'max':max(r['frames']),'slow':len([t for t in r['frames'] if t>34]),'page':r['page']} for r in results]))
 b.close()
