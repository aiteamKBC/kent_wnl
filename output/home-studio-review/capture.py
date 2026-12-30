import json
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path('output/home-studio-review')
with sync_playwright() as p:
 b=p.chromium.launch()
 page=b.new_page(viewport={'width':1440,'height':1000},reduced_motion='reduce')
 page.goto('http://localhost:5173/ar',wait_until='networkidle',timeout=60000)
 page.screenshot(path=str(out/'baseline-light.png'),full_page=True)
 print(page.locator('body').inner_text()[:1600])
 print(page.locator('.kent-home img').evaluate_all('(imgs)=>imgs.map(i=>({src:i.currentSrc,loaded:i.complete&&i.naturalWidth>0,section:i.closest("[data-home-section]")?.dataset.homeSection}))'))
 b.close()
