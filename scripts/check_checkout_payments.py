"""Actual checkout UI and Django handlers, with only the external Paymob service simulated."""
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/checkout-payment-check'
OUT.mkdir(exist_ok=True)
os.environ.update(DATABASE_URL=f'sqlite:///{OUT.as_posix()}/qa-{os.getpid()}.sqlite3',
    SUPABASE_STORAGE_ENABLED='False', DB_TRANSACTION_POOLER='False',
    DJANGO_SETTINGS_MODULE='config.settings.dev', DJANGO_ALLOW_ASYNC_UNSAFE='true')
sys.path.insert(0, str(ROOT / 'backend'))
sys.path.append(str(ROOT / 'backend/.venv/Lib/site-packages'))
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
from django.test import Client, override_settings
from django.contrib.auth.models import User
from django.urls import reverse
from apps.catalog.models import Product, CrystalProduct
from apps.orders.tests import OrderFixtures, PAYMOB_ON, paymob_response
from apps.orders.models import Order, PaymentStatus, PaymentAttempt
from apps.orders import paymob
from apps.leads.models import QuoteRequest
from playwright.sync_api import sync_playwright, expect


class Fixtures(OrderFixtures):
    pass


def main():
    call_command('migrate', verbosity=0)
    Fixtures.setUpTestData()
    f = Fixtures
    desk_set = Product.objects.create(slug='checkout-set', name_ar='طقم اختبار', name_en='Test set',
        collection=f.collection, product_type=f.product.product_type, is_full_set=True,
        price_egp=1000, show_price=True, is_purchasable=True)
    crystal = CrystalProduct.objects.create(slug='checkout-crystal', name_ar='كريستال اختبار', name_en='Test crystal',
        color='gold', price=200, show_price=True, is_purchasable=True)
    client, admin_client = Client(), Client()
    admin_client.force_login(User.objects.create_superuser('checkout-qa', 'qa@example.invalid', 'isolated-only'))
    cases = [('piece', f.product, f'/ar/products/{f.product.slug}'),
             ('set', desk_set, f'/ar/products/{desk_set.slug}'),
             ('crystal', crystal, f'/ar/crystal/{crystal.slug}')]
    captured = []
    report = {'scope': 'Actual browser and Django handlers; isolated database. Paymob HTTP response and transaction events simulated with test credentials. No real charge.', 'checks': [], 'page_errors': []}

    def intention(*args, **kwargs):
        payload = kwargs['json']
        number = 700000 + len(captured)
        captured.append({'id': number, 'payload': payload})
        return paymob_response(id=f'intention_{number}', intention_order_id=number, client_secret=f'qa_{number}')

    def notify(order, succeeded):
        obj = {'id': 900000 + order.pk + (10000 if succeeded else 0), 'pending': False,
            'amount_cents': int(order.total * 100), 'success': succeeded, 'is_auth': False,
            'is_capture': False, 'is_standalone_payment': True, 'is_voided': False, 'is_refunded': False,
            'is_3d_secure': True, 'integration_id': 111, 'has_parent_transaction': False,
            'order': {'id': int(order.paymob_order_id), 'merchant_order_id': order.reference},
            'created_at': '2026-12-28T10:00:00', 'currency': 'EGP',
            'source_data': {'pan': '2346', 'type': 'card', 'sub_type': 'MasterCard'},
            'error_occured': False, 'owner': 42}
        digest = paymob.transaction_hmac(obj, PAYMOB_ON['HMAC_SECRET'])
        response = client.post(f'/api/payments/paymob/webhook/?hmac={digest}',
            json.dumps({'type': 'TRANSACTION', 'obj': obj}), content_type='application/json')
        assert response.status_code == 200
        order.refresh_from_db()
        assert order.payment_status == (PaymentStatus.PAID if succeeded else PaymentStatus.FAILED)

    with patch('apps.orders.paymob.requests.post', side_effect=intention), sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={'width': 1440, 'height': 1000}, reduced_motion='reduce')
        page = context.new_page()
        page.set_default_timeout(20000)
        page.on('pageerror', lambda error: report['page_errors'].append(str(error)))
        def api(route):
            request = route.request
            url = urlsplit(request.url)
            response = client.generic(request.method, url.path + ('?' + url.query if url.query else ''),
                data=request.post_data_buffer or b'', content_type=request.headers.get('content-type', 'application/json'))
            route.fulfill(status=response.status_code, body=response.content,
                headers={'Content-Type': response.get('Content-Type', 'application/json')})
        context.route('**/api/**', api)
        context.route('https://accept.paymob.test/**', lambda route: route.fulfill(
            content_type='text/html', body='<h1>Simulated Paymob checkout — test only</h1>'))

        def enter_checkout(path, method, width):
            page.set_viewport_size({'width': width, 'height': 1000})
            page.goto('http://localhost:5173' + path, wait_until='domcontentloaded')
            expect(page.locator('.set-detail-buy')).to_be_enabled(timeout=40000)
            page.locator('.set-detail-buy').click()
            page.wait_for_url('**/checkout')
            expect(page.locator('input[name="name"]')).to_be_visible()
            page.locator('input[name="name"]').fill('عميل اختبار')
            page.locator('input[name="phone"]').fill('01001234567')
            page.locator('input[name="email"]').fill('customer@example.invalid')
            page.locator('input[name="city"]').fill('القاهرة')
            page.locator('input[name="address_line1"]').fill('عنوان تجريبي ١')
            page.locator('select').nth(1).select_option(str(f.cairo.pk), force=True)
            page.locator(f'input[name="payment_method"][value="{method}"]').check()
            page.locator('input[name="terms"]').check()

        for label, item, path in cases:
            for method in ['COD', 'PAYMOB']:
                enter_checkout(path, method, 390 if label == 'crystal' else 1440)
                page.locator('button[type="submit"]').click()
                if method == 'PAYMOB':
                    page.wait_for_url('https://accept.paymob.test/**')
                    order = Order.objects.latest('pk')
                    assert order.payment_status == PaymentStatus.PENDING
                    assert captured[-1]['payload']['amount'] == int(order.total * 100)
                    notify(order, True)
                    redirect = urlsplit(captured[-1]['payload']['redirection_url'])
                    page.goto('http://localhost:5173' + redirect.path + '?' + redirect.query)
                else:
                    page.wait_for_url('**/checkout/result?*')
                    order = Order.objects.latest('pk')
                    assert order.payment_status == PaymentStatus.PENDING
                expect(page.locator('main')).to_contain_text(order.reference)
                dashboard = admin_client.get(reverse('admin:orders_order_change', args=[order.pk]))
                assert dashboard.status_code == 200 and order.reference.encode() in dashboard.content
                report['checks'].append(f'{label}/{method}: checkout, delivery, total, payment status and admin saved')
                print(report['checks'][-1], flush=True)
                page.screenshot(path=str(OUT / f'{label}-{method}.png'))

        # Declined payment -> return page -> retry -> successful callback on the same order.
        enter_checkout(cases[0][2], 'PAYMOB', 390)
        page.locator('button[type="submit"]').click()
        page.wait_for_url('https://accept.paymob.test/**')
        order = Order.objects.latest('pk')
        count = Order.objects.count()
        notify(order, False)
        redirect = urlsplit(captured[-1]['payload']['redirection_url'])
        page.goto('http://localhost:5173' + redirect.path + '?' + redirect.query)
        page.get_by_role('button', name='إعادة محاولة الدفع', exact=True).click()
        page.wait_for_url('https://accept.paymob.test/**')
        order.refresh_from_db()
        notify(order, True)
        assert Order.objects.count() == count
        assert order.payment_attempts.count() == 2
        report['checks'].append('declined online payment: retry succeeded on the same order, with two recorded attempts')
        print(report['checks'][-1], flush=True)

        # Unpriced products still collect delivery/payment preference, without initiating payment.
        for label, item, path in cases:
            if label == 'crystal':
                item.price = None
            else:
                item.price_egp = None
            item.is_purchasable = False
            item.save()
            before = PaymentAttempt.objects.count()
            enter_checkout(path, 'PAYMOB', 390)
            expect(page.locator('.cart-summary')).to_contain_text('بانتظار تأكيد السعر')
            page.locator('button[type="submit"]').click()
            expect(page.locator('main')).to_contain_text('تم استلام طلبك')
            quote = QuoteRequest.objects.latest('pk')
            assert quote.request_details['checkout']['payment_method'] == 'PAYMOB'
            assert quote.request_details['checkout']['city'] == 'القاهرة'
            assert PaymentAttempt.objects.count() == before
            dashboard = admin_client.get(reverse('admin:leads_quoterequest_change', args=[quote.pk]))
            assert dashboard.status_code == 200 and 'عنوان تجريبي'.encode() in dashboard.content
            report['checks'].append(f'{label}/unpriced: delivery and online preference received by admin without a payment attempt')
            print(report['checks'][-1], flush=True)
        browser.close()
    assert not report['page_errors'], report['page_errors']
    (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    with override_settings(ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
        SITE_URL='https://kent.example', BACKEND_URL='https://kent.example', PAYMOB=PAYMOB_ON,
        PAYMENT_DEMO=False, FORM_RATE_LIMIT='1000/h', EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
        STORAGES={'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
                  'private': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
                  'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}), \
        patch('apps.orders.views.queue_order_emails'), patch('apps.leads.purchase_requests.queue_quote_emails'):
        main()
