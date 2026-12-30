"""Read-only live catalogue checks; submissions are blocked in this browser context."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out = Path(__file__).resolve().parents[1] / 'output/four-buttons'
out.mkdir(exist_ok=True)
report = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--enable-unsafe-swiftshader'])
    context = browser.new_context(viewport={'width': 1440, 'height': 1000}, reduced_motion='reduce')
    context.route('**/api/**', lambda route: route.continue_() if route.request.method == 'GET' else route.abort())
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('console', lambda msg: print('console:', msg.text, flush=True) if msg.type == 'error' else None)
    page.on('requestfailed', lambda request: print('request failed:', request.url, request.failure, flush=True))
    for slug in ['velora-set', 'trust-black-set']:
        page.goto(f'http://localhost:5173/ar/products/{slug}', wait_until='domcontentloaded', timeout=60000)
        expect(page.locator('.set-detail-buy')).to_be_enabled(timeout=60000)
        expect(page.locator('.set-detail-personalize')).to_be_visible()
        page.locator('.set-detail-actions').screenshot(path=str(out / f'live-{slug}-buttons.png'))
        page.locator('.set-detail-buy').click()
        expect(page.get_by_role('dialog')).to_contain_text('تأكيد طلب الشراء')
        page.get_by_role('dialog').get_by_role('button', name='إلغاء', exact=True).click()
        if slug == 'trust-black-set':
            page.locator('.set-detail-3d').first.click()
            try:
                page.wait_for_function('document.querySelector("model-viewer")?.loaded === true', timeout=90000)
            except Exception:
                page.screenshot(path=str(out / 'live-3d-failure.png'))
                print(page.locator('main').inner_text(), flush=True)
                raise
            page.locator('model-viewer').screenshot(path=str(out / 'live-trust-black-3d.png'))
            report.append({'product': slug, 'buy_modal': True, 'model_loaded': True})
        else:
            expect(page.locator('.set-detail-3d').first).to_be_disabled()
            report.append({'product': slug, 'buy_modal': True, 'model_missing': True})
        print(report[-1], flush=True)
    browser.close()
assert not errors, errors
(out / 'live-report.json').write_text(json.dumps(report, indent=2), encoding='utf8')
