"""Inspect checkout entry points against the local catalogue without submitting orders."""
import json
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out = Path(__file__).resolve().parents[1] / 'output/checkout-payment-check'
with urllib.request.urlopen('http://127.0.0.1:8000/api/crystal/', timeout=30) as response:
    crystals = json.load(response)
crystal = next(item for item in crystals if item.get('in_stock') is not False)
paths = ['/ar/products/velora-set', '/ar/products/trust-set', '/ar/crystal/' + crystal['slug']]
report = []
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for index, path in enumerate(paths):
        context = browser.new_context(viewport={'width': 1440, 'height': 1000}, reduced_motion='reduce')
        context.route('**/api/**', lambda route: route.continue_() if route.request.method == 'GET' else route.abort())
        page = context.new_page()
        page.on('response', lambda response: print({'api_error': response.url, 'status': response.status}, flush=True) if '/api/' in response.url and response.status >= 400 else None)
        page.goto('http://localhost:5173' + path, wait_until='domcontentloaded')
        expect(page.locator('.set-detail-buy')).to_be_enabled(timeout=60000)
        page.locator('.set-detail-buy').click()
        page.wait_for_url('**/checkout')
        expect(page.locator('input[name="name"]')).to_be_visible()
        expect(page.locator('input[name="address_line1"]')).to_be_visible()
        expect(page.locator('input[name="payment_method"][value="COD"]')).to_be_attached()
        page.locator('input[name="payment_method"][value="PAYMOB"]').check()
        page.locator('.checkout-content').screenshot(path=str(out / f'live-checkout-{index}.png'))
        report.append({'path': path, 'checkout': True, 'address': True, 'both_payment_choices': True, 'submitted': False})
        print(report[-1], flush=True)
        context.close()
    browser.close()
(out / 'live-report.json').write_text(json.dumps(report, indent=2), encoding='utf8')
