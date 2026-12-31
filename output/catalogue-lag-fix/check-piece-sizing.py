import sys, os, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'runtime'))
from playwright.sync_api import sync_playwright
out = Path(__file__).parent
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'], 'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    errors = []
    for label, width in [('desktop', 1440), ('mobile', 390)]:
        page = browser.new_page(viewport={'width': width, 'height': 1000})
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto('http://localhost:5173/ar/products?type=pen-holders', wait_until='domcontentloaded')
        page.locator('.catalog-product-card').first.wait_for(timeout=60000)
        cookie = page.get_by_role('button', name='الضرورية فقط', exact=True)
        if cookie.count(): cookie.click()
        page.locator('.catalog-product-card').first.scroll_into_view_if_needed()
        page.wait_for_function("[...document.querySelectorAll('.catalog-product-card img')].slice(0,3).every(i=>i.complete && i.naturalWidth>0)", timeout=60000)
        page.wait_for_timeout(500)
        page.screenshot(path=str(out / f'pieces-{label}.png'))
        print(label, page.evaluate("""() => ({overflow:document.documentElement.scrollWidth>innerWidth, cards:[...document.querySelectorAll('.catalog-product-card .tile[data-product-stage]')].slice(0,3).map(el=>({stage:el.dataset.productStage,scale:el.style.getPropertyValue('--card-scale'),width:el.clientWidth,image:el.querySelector('img')?.complete}))})"""))
        page.close()
    print('errors', json.dumps(errors))
    browser.close()
