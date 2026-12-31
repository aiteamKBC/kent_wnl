import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
rows=json.loads(Path('output/nameplate-audit/catalog.json').read_text(encoding='utf8'))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 page=b.new_page(viewport={'width':1100,'height':900});page.goto('http://localhost:5173/ar/personalization');page.locator('h1').wait_for()
 page.evaluate("document.body.innerHTML='<main style=\"display:grid;grid-template-columns:repeat(2,500px);gap:20px;background:white\"></main>'")
 unique={r['plates'][0]:r for r in rows if r.get('face')}
 for slug,r in unique.items():
  page.evaluate('''async r=>{const {catalogCanvasImage}=await import('/src/lib/catalogCutoutImages.ts');const {studioImageUrl}=await import('/src/lib/studioImages.ts'); const img=new Image();img.crossOrigin='anonymous';img.src=catalogCanvasImage(r.source)??studioImageUrl(r.source);await img.decode();const box=document.createElement('section');box.innerHTML='<div>'+r.plates[0]+'</div>';const c=document.createElement('canvas');c.width=500;c.height=500;const x=c.getContext('2d');x.drawImage(img,0,0,500,500);x.font='12px sans-serif';for(let i=0;i<=100;i+=5){x.strokeStyle='rgba(0,140,255,.3)';x.beginPath();x.moveTo(i*5,0);x.lineTo(i*5,500);x.moveTo(0,i*5);x.lineTo(500,i*5);x.stroke();x.fillStyle='red';x.fillText(i,i*5,12);x.fillText(i,0,i*5)}box.append(c);document.querySelector('main').append(box)}''',r)
 for i in range(0,len(unique),4):
  page.evaluate('(n)=>[...document.querySelectorAll("main>section")].forEach((e,i)=>e.style.display=i>=n&&i<n+4?"block":"none")',i)
  page.screenshot(path=f'output/nameplate-audit/grid-{i}.png',full_page=True)
 b.close()
