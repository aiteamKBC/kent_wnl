from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.catalog.models import CrystalProduct, Product

from . import paymob
from . import tests as order_tests
from .models import Order, PaymentStatus
from .tests import PAYMOB_ON, OrderFixtures, paymob_response


@override_settings(PAYMOB=PAYMOB_ON, SITE_URL='https://kent.example', BACKEND_URL='https://kent.example', PAYMENT_DEMO=False, FORM_RATE_LIMIT='1000/h')
class CheckoutFlowTests(OrderFixtures, TestCase):
    def test_each_catalog_kind_reaches_admin_with_cod_or_confirmed_online_payment(self):
        desk_set = Product.objects.create(slug='qa-set', name_ar='طقم تجريبي', collection=self.collection,
            product_type=self.product.product_type, is_full_set=True, price_egp=1000, show_price=True, is_purchasable=True)
        crystal = CrystalProduct.objects.create(slug='qa-crystal', name_ar='كريستال', color='gold', price=200, is_purchasable=True)
        admin_user = User.objects.create_superuser('checkout-admin', 'admin@example.com', 'test-password')
        for item, kind in [(self.product, 'product'), (desk_set, 'product'), (crystal, 'crystal')]:
            for method in ['COD', 'PAYMOB']:
                with self.subTest(item=item.slug, method=method):
                    payload = self.payload(payment_method=method, items=[{'kind': kind, 'product': item.slug, 'qty': 1}])
                    with patch('apps.orders.paymob.requests.post', return_value=paymob_response()) as provider:
                        response = self.post(payload)
                    self.assertEqual(response.status_code, 201, response.content)
                    order = Order.objects.get(reference=response.json()['reference'])
                    self.assertEqual(order.payment_status, PaymentStatus.PENDING)
                    if method == 'PAYMOB':
                        sent = provider.call_args.kwargs['json']
                        self.assertEqual(sent['amount'], int(order.total * 100))
                        self.assertEqual(sum(row['amount'] for row in sent['items']), sent['amount'])
                        # Give each isolated mock intention a distinct provider id.
                        unique_id = 987654 + order.pk
                        order.paymob_order_id = str(unique_id)
                        order.save(update_fields=['paymob_order_id'])
                        order.payment_attempts.update(provider_order_id=str(unique_id))
                        result = order_tests.PaymobTests.callback(self, order, txn_id=1000 + order.pk,
                            order={'id': unique_id, 'merchant_order_id': order.reference})
                        self.assertEqual(result.status_code, 200)
                        order.refresh_from_db()
                        self.assertEqual(order.payment_status, PaymentStatus.PAID)
                    else:
                        provider.assert_not_called()
                    self.client.force_login(admin_user)
                    dashboard = self.client.get(reverse('admin:orders_order_change', args=[order.pk]))
                    self.assertContains(dashboard, order.reference)
                    self.assertContains(dashboard, str(order.get_payment_method_display()))
                    self.client.logout()

    @override_settings(SITE_URL='http://localhost:5173', BACKEND_URL='http://127.0.0.1:8000')
    def test_local_callbacks_block_real_payment_before_creating_an_order(self):
        self.assertTrue(paymob.is_configured())
        self.assertFalse(paymob.is_checkout_ready())
        self.assertFalse(self.client.get(reverse('orders:checkout-options')).json()['online'])
        with patch('apps.orders.paymob.requests.post') as provider:
            self.assertEqual(self.post(self.payload(payment_method='PAYMOB')).status_code, 503)
        provider.assert_not_called()
        self.assertFalse(Order.objects.exists())

    def test_checkout_options_expose_no_credentials(self):
        response = self.client.get(reverse('orders:checkout-options'))
        self.assertEqual(response.json(), {'online': True, 'mode': 'test'})
        for secret in ['SECRET_KEY', 'PUBLIC_KEY', 'HMAC_SECRET', PAYMOB_ON['SECRET_KEY']]:
            self.assertNotIn(secret, response.content.decode())
