from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import CrystalProduct, Product, ProductImage, ProductType, SetComponent
from apps.orders.models import Order, PaymentAttempt
from apps.orders.tests import OrderFixtures

from .models import QuoteRequest


class PurchaseRequestTests(OrderFixtures, TestCase):
    def setUp(self):
        cache.clear()
        patcher = patch('apps.leads.purchase_requests.queue_quote_emails')
        self.notifications = patcher.start()
        self.addCleanup(patcher.stop)
        self.product.price_egp = None
        self.product.is_purchasable = False
        self.product.save()

    def payload(self):
        return {
            'name': 'Purchase Test', 'phone': '01001234567', 'country': 'EG',
            'privacy_consent': True,
            'items': [{'product': self.product.slug, 'finish': self.walnut.slug, 'quantity': 2}],
        }

    def post(self, data):
        return self.client.post(reverse('leads:purchase-request'), data, content_type='application/json')

    def test_unpriced_request_saves_product_finish_and_quantity_without_payment(self):
        response = self.post(self.payload())
        self.assertEqual(response.status_code, 201, response.content)
        quote = QuoteRequest.objects.get(reference=response.json()['reference'])
        self.assertEqual((quote.product, quote.finish, quote.quantity), (self.product, self.walnut, 2))
        self.assertEqual(quote.request_details['intent'], 'purchase')
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(PaymentAttempt.objects.count(), 0)
        self.assertEqual(self.notifications.call_count, 1)

    def test_invalid_basket_is_atomic_and_rejects_wrong_finish_or_missing_product(self):
        for invalid in [{'product': 'missing', 'quantity': 1}, {'product': self.product.slug, 'finish': self.black.slug, 'quantity': 1}]:
            payload = self.payload()
            payload['items'].append(invalid)
            self.assertEqual(self.post(payload).status_code, 400)
            self.assertEqual(QuoteRequest.objects.count(), 0)
        self.notifications.assert_not_called()

    def test_total_stock_is_checked_across_duplicate_lines(self):
        self.product.track_stock = True
        self.product.stock_quantity = 3
        self.product.save()
        payload = self.payload()
        payload['items'] *= 2
        self.assertEqual(self.post(payload).status_code, 400)
        self.assertFalse(QuoteRequest.objects.exists())

    def test_multiple_items_receive_separate_admin_references(self):
        payload = self.payload()
        payload['items'].append({'product': self.pen.slug, 'quantity': 1})
        response = self.post(payload)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(len(response.json()['references']), 2)
        self.assertEqual(QuoteRequest.objects.count(), 2)

    def test_personalized_cart_request_keeps_full_downloads_in_admin(self):
        plate = Product.objects.create(
            slug='velora-nameplate', name_ar='لوحة فلورا', collection=self.collection,
            product_type=ProductType.objects.create(slug='nameplates', name_ar='لوحات'),
            is_personalizable=True,
        )
        ProductImage.objects.create(product=plate, image_url='https://example.com/velora-nameplate.png', is_primary=True)
        SetComponent.objects.create(set=self.product, piece=plate)
        self.product.is_full_set = True
        self.product.is_personalizable = True
        self.product.engraving_template = 'velora'
        self.product.save()
        payload = self.payload()
        payload['items'][0]['personalization'] = {
            'line1': 'اختبار الاسم', 'line2': 'المدير', 'style': 'classic', 'engraving': 'gold',
        }
        response = self.post(payload)
        self.assertEqual(response.status_code, 201, response.content)
        quote = QuoteRequest.objects.get()
        self.assertEqual(quote.request_kind, 'personalization')
        self.assertEqual(quote.request_details['line1'], 'اختبار الاسم')
        self.client.force_login(User.objects.create_superuser('purchase-admin', 'test@example.com', 'test-password'))
        for kind in ['full-png', 'full-dxf']:
            download = self.client.get(reverse('admin:leads_engraving_file', args=[quote.pk, kind]))
            self.assertEqual(download.status_code, 200, download.content[:100])
            self.assertIn('attachment', download['Content-Disposition'])

    def test_consent_and_item_limits_are_required(self):
        for patch_data in [{'privacy_consent': False}, {'items': []}, {'items': [{'product': self.product.slug, 'quantity': 0}]}]:
            self.assertEqual(self.post({**self.payload(), **patch_data}).status_code, 400)
        self.assertEqual(QuoteRequest.objects.count(), 0)

    def test_crystal_selection_is_named_from_catalog(self):
        crystal = CrystalProduct.objects.create(slug='test-crystal', name_ar='كريستال', color='gold', price=None)
        payload = self.payload()
        payload['items'] = [{'crystal': crystal.slug, 'quantity': 1}]
        response = self.post(payload)
        self.assertEqual(response.status_code, 201, response.content)
        quote = QuoteRequest.objects.get()
        self.assertEqual(quote.request_details['item_name'], crystal.name)
        self.assertEqual(quote.request_details['color'], 'gold')

    def test_checkout_saves_address_and_payment_preference_without_charging(self):
        payload = self.payload()
        payload['email'] = 'customer@example.com'
        payload['checkout'] = {'governorate': self.cairo.pk, 'city': 'Cairo',
            'address_line1': 'Test street', 'payment_method': 'PAYMOB'}
        response = self.post(payload)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertTrue(response.json()['request_only'])
        quote = QuoteRequest.objects.get()
        self.assertEqual(quote.request_details['checkout']['payment_method'], 'PAYMOB')
        self.assertEqual(quote.request_details['checkout']['payment_status'], 'AWAITING_PRICE')
        self.assertEqual(quote.request_details['checkout']['address_line1'], 'Test street')
        self.assertEqual(PaymentAttempt.objects.count(), 0)

    def test_checkout_validates_address_online_email_and_crystal_stock(self):
        payload = self.payload()
        payload['checkout'] = {'governorate': self.cairo.pk, 'city': 'Cairo',
            'address_line1': 'Test street', 'payment_method': 'PAYMOB'}
        self.assertEqual(self.post(payload).status_code, 400)
        payload['email'] = 'customer@example.com'
        payload['checkout']['governorate'] = self.closed.pk
        self.assertEqual(self.post(payload).status_code, 400)
        crystal = CrystalProduct.objects.create(slug='sold-out', name_ar='كريستال', color='gold', track_stock=True, stock_quantity=0)
        payload.pop('checkout')
        payload['items'] = [{'crystal': crystal.slug, 'quantity': 1}]
        self.assertEqual(self.post(payload).status_code, 400)
        self.assertFalse(QuoteRequest.objects.exists())
