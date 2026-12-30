"""Browser + real Django request handlers, isolated SQLite; never writes to the shop DB."""
import io
import faulthandler
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/four-buttons'
OUT.mkdir(exist_ok=True)
os.environ.update(DATABASE_URL=f'sqlite:///{OUT.as_posix()}/qa-{os.getpid()}.sqlite3', SUPABASE_STORAGE_ENABLED='False',
                  DB_TRANSACTION_POOLER='False', DJANGO_SETTINGS_MODULE='config.settings.dev',
                  DJANGO_ALLOW_ASYNC_UNSAFE='true', PYTHONIOENCODING='utf-8')
sys.path.insert(0, str(ROOT / 'backend'))
sys.path.append(str(ROOT / 'backend/.venv/Lib/site-packages'))
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
from django.test import Client, override_settings
from django.contrib.auth.models import User
from apps.catalog.models import Collection, ProductType, Product, Finish, ProductImage, SetComponent
from apps.leads.models import QuoteRequest
from apps.orders.models import Order, PaymentAttempt
from playwright.sync_api import sync_playwright, expect
import ezdxf


def main():
    faulthandler.dump_traceback_later(45, repeat=True)
    settings.ALLOWED_HOSTS = ['testserver', 'localhost', '127.0.0.1']
    settings.FORM_RATE_LIMIT = '1000/h'
    call_command('migrate', verbosity=0)
    finish = Finish.objects.create(slug='velora-brown', name_ar='بني', name_en='Brown', swatch_hex='#583c22')
    collection = Collection.objects.create(slug='velora', name_ar='فلورا', name_en='Velora')
    sets = ProductType.objects.create(slug='full-sets', name_ar='أطقم')
    plates = ProductType.objects.create(slug='nameplates', name_ar='لوحات')
    assets = json.loads((ROOT / 'output/catalog-reference-20261227/assets.json').read_text('utf8'))
    plate_file = next(Path(value['path']) for key, value in assets.items() if '0d7ba3cd28da1e4d402d7c1e67a35517' in key)
    set_file = next(Path(value['path']) for key, value in assets.items() if '8b28eaa0fdb65686fd918aebd88522e6' in key)
    plate = Product.objects.create(slug='velora-nameplate', name_ar='لوحة فلورا', name_en='Velora plate',
        collection=collection, product_type=plates, is_personalizable=True, default_finish=finish, engraving_template='velora')
    product = Product.objects.create(slug='velora-set', name_ar='طقم فلورا', name_en='Velora set',
        collection=collection, product_type=sets, is_full_set=True, is_personalizable=True, default_finish=finish)
    model_product = Product.objects.create(slug='trust-black-set', name_ar='طقم تراست الأسود', name_en='Trust black set',
        collection=collection, product_type=sets, is_full_set=True, is_personalizable=True, default_finish=finish,
        model_3d='products/trust-black-set/3d/test.glb')
    for item in [plate, product, model_product]:
        item.finishes.add(finish)
        ProductImage.objects.create(product=item, finish=finish, is_primary=True,
            image_url=f'http://localhost:5173/qa-assets/{"products/reference-20261227/0d7ba3cd28da1e4d402d7c1e67a35517" if item == plate else "set"}.jpg')
    SetComponent.objects.create(set=product, piece=plate, finish=finish)
    SetComponent.objects.create(set=model_product, piece=plate, finish=finish)
    client = Client()
    admin_client = Client()
    admin_client.force_login(User.objects.create_superuser('qa-only', 'qa@example.invalid', 'isolated-test-password'))
    report = {'environment': 'Chromium + actual Django handlers, isolated SQLite and files; no real payments or notifications', 'checks': [], 'errors': []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--use-angle=swiftshader'])
        context = browser.new_context(viewport={'width': 1440, 'height': 1000}, reduced_motion='reduce')
        page = context.new_page()
        page.on('pageerror', lambda error: report['errors'].append(str(error)))
        def api(route):
            request = route.request
            url = urlsplit(request.url)
            print('API', request.method, url.path, flush=True)
            response = client.generic(request.method, url.path + ('?' + url.query if url.query else ''),
                data=request.post_data_buffer or b'', content_type=request.headers.get('content-type', 'application/json'))
            route.fulfill(status=response.status_code, body=response.content,
                          headers={'Content-Type': response.get('Content-Type', 'application/json')})
        context.route('**/api/**', api)
        context.route('**/qa-assets/**', lambda route: route.fulfill(
            body=(plate_file if '0d7ba3cd28da1e4d402d7c1e67a35517' in route.request.url else set_file).read_bytes(), content_type='image/jpeg'))
        context.route('**/products/trust-black-set/3d/test.glb*', lambda route: route.fulfill(
            body=(ROOT / 'output/trust-black-3d/trust-black-set.glb').read_bytes(), content_type='model/gltf-binary'))
        def contact():
            dialog = page.get_by_role('dialog')
            try:
                expect(dialog).to_be_visible(timeout=30000)
            except Exception:
                page.screenshot(path=str(OUT / 'failure.png'))
                (OUT / 'failure.txt').write_text(page.locator('body').inner_text(), encoding='utf8')
                raise
            dialog.locator('input[name="name"]').fill('اختبار الطلب')
            dialog.locator('input[name="phone"]').fill('01001234567')
            dialog.locator('input[name="privacy_consent"]').check()
            dialog.locator('button[type="submit"]').click()
            expect(dialog).to_contain_text('تم استلام طلب الشراء')
            expect(dialog).to_contain_text('KQ-')
        for width in [1440, 390]:
            print('Testing viewport', width, flush=True)
            page.set_viewport_size({'width': width, 'height': 1000})
            page.goto('http://localhost:5173/ar/products/velora-set')
            expect(page.locator('.set-detail-buy')).to_be_enabled(timeout=20000)
            expect(page.locator('.set-detail-personalize')).to_be_enabled()
            expect(page.locator('.set-detail-3d').first).to_be_disabled()
            page.locator('.set-detail-buy').click()
            contact()
            print('Buy request complete', flush=True)
            assert QuoteRequest.objects.latest('pk').product == product
            report['checks'].append(f'{width}px: buy now saved unpriced product and contact in admin')
            page.goto('http://localhost:5173/ar/products/velora-set')
            page.locator('.set-detail-actions > .set-detail-cart').click()
            page.goto('http://localhost:5173/ar/cart')
            page.get_by_role('button', name='إرسال طلب الشراء', exact=True).click()
            contact()
            print('Cart request complete', flush=True)
            report['checks'].append(f'{width}px: add to cart and submit purchase request saved to admin')
            page.evaluate('localStorage.removeItem("kent-cart")')
            page.goto('http://localhost:5173/ar/products/velora-set')
            page.locator('.set-detail-personalize').click()
            page.locator('input[name="engravingName"]').fill('حبيبة حلمي')
            page.locator('input[name="engravingTitle"]').fill('المدير التنفيذي')
            logo = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><path d="M10 10H90V90H10Z"/></svg>'
            page.locator('input[type="file"]').first.set_input_files({'name': 'logo.svg', 'mimeType': 'image/svg+xml', 'buffer': logo})
            page.get_by_role('button', name='شراء', exact=True).first.click()
            contact()
            print('Personalization request complete', flush=True)
            quote = QuoteRequest.objects.latest('pk')
            assert quote.request_details['line1'] == 'حبيبة حلمي'
            assert quote.request_details['line2'] == 'المدير التنفيذي'
            assert quote.attachments.count() == 1 and quote.personalization_preview
            for kind in ['full-png', 'full-dxf']:
                response = admin_client.get(f'/admin/leads/quoterequest/{quote.pk}/engraving/{kind}/')
                assert response.status_code == 200, response.content[:300]
                (OUT / f'{width}-{kind}.{kind.split("-")[1]}').write_bytes(response.content)
                if kind == 'full-dxf':
                    drawing = ezdxf.read(io.StringIO(response.content.decode()))
                    assert drawing.modelspace().query('SPLINE')
                    assert drawing.modelspace().query('LWPOLYLINE[layer=="CUSTOMER_TEXT"]')
                    assert drawing.modelspace().query('LWPOLYLINE[layer=="CUSTOMER_LOGO"]')
                    assert not drawing.audit().errors
            report['checks'].append(f'{width}px: personalization with Arabic name/title/logo saved; full PNG + audited DXF downloaded from admin')
            page.screenshot(path=str(OUT / f'{width}-confirmation.png'))
        page.goto('http://localhost:5173/ar/products/trust-black-set')
        expect(page.locator('.set-detail-3d').first).to_be_enabled()
        page.locator('.set-detail-3d').first.click()
        page.wait_for_function('document.querySelector("model-viewer")?.loaded === true', timeout=90000)
        page.screenshot(path=str(OUT / 'trust-black-3d.png'))
        report['checks'].append('Trust black: actual provided GLB loaded in WebGL viewer')
        assert Order.objects.count() == 0 and PaymentAttempt.objects.count() == 0
        assert not report['errors'], report['errors']
        browser.close()
    faulthandler.cancel_dump_traceback_later()
    (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    with override_settings(STORAGES={
        'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
        'private': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
    }), patch('apps.leads.views.queue_quote_emails'), patch('apps.leads.purchase_requests.queue_quote_emails'):
        main()
