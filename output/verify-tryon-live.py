import json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path('output/catalogue-lag-fix/runtime').resolve()))
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

out = Path('output/tryon-live')
out.mkdir(exist_ok=True)
photo = Image.new('RGB', (800, 600), '#d9d3c9')
draw = ImageDraw.Draw(photo)
draw.polygon([(160,450),(640,450),(560,270),(240,270)], fill='#987452', outline='#68482f', width=3)
draw.rectangle((170,450,185,590),fill='#68482f')
draw.rectangle((615,450,630,590),fill='#68482f')
photo.save(out/'diagnostic-desk.jpg')
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'], 'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    page = browser.new_page(viewport={'width':1440,'height':1000})
    # This check exercises server rendering; avoid duplicating the heavy GLB in WebGL.
    page.route('**/*.glb*', lambda route: route.abort())
    page.set_default_timeout(60000)
    page.goto('http://localhost:5173/ar/products/linora-set')
    page.locator('.set-detail-3d').wait_for(timeout=60000)
    page.locator('.set-detail-3d').click()
    button = page.locator('.set-detail-desk-preview')
    assert button.is_enabled(), 'Desk preview still unavailable'
    button.screenshot(path=str(out/'enabled-button.png'))
    button.click()
    print('Desk dialog opened',flush=True)
    page.locator('input[type=file]').set_input_files(str(out/'diagnostic-desk.jpg'))
    frame=page.locator('.tryon-frame')
    frame.wait_for()
    for x,y in [(0.2,0.75),(0.8,0.75),(0.7,0.45),(0.3,0.45)]:
        box=frame.bounding_box()
        frame.click(position={'x':box['width']*x,'y':box['height']*y})
    page.locator('.tryon-width input').fill('160')
    print('Photo and corners ready',flush=True)
    start=time.monotonic()
    with page.expect_response(lambda r: '/api/try-on/' in r.url and r.request.method=='POST',timeout=360000) as pending:
        page.locator('.tryon-actions .k-btn-primary').click(no_wait_after=True, timeout=360000)
    response=pending.value
    assert response.status == 202, f'Preview API returned {response.status}'
    data=response.json()
    print(json.dumps({'http':response.status,'response':data,'elapsed':round(time.monotonic()-start,1)},ensure_ascii=False),flush=True)
    (out/'response.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    result=page.locator('.tryon-result')
    result.wait_for(timeout=330000)
    page.wait_for_function("document.querySelector('.tryon-result')?.naturalWidth > 0")
    result.screenshot(path=str(out/'rendered-result.png'))
    page.screenshot(path=str(out/'completed-dialog.png'))
    browser.close()
