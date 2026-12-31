from datetime import timedelta
from io import BytesIO
from django.test import TestCase, override_settings
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from .models import ConsumerPolicy, Order, OrderItem, ReturnRequest
from .services import make_token
from .tests import OrderFixtures, PAYMOB_OFF

@override_settings(SALES_EMAIL='', PAYMOB=PAYMOB_OFF)
class ProtectionTests(OrderFixtures, TestCase):
    def order(self, delivered=True):
        order = Order.objects.create(name='Test', phone='01000000000', governorate=self.cairo, city='Cairo', address_line1='Test street', subtotal=100, shipping_fee=0, total=100, payment_method='COD')
        OrderItem.objects.create(order=order, product=self.product, qty=2, unit_price=50)
        if delivered:
            order.fulfillment_status='DELIVERED'
            order.save(update_fields=['fulfillment_status'])
        return order
    def url(self, order):
        return reverse('orders:order-returns', args=[order.reference])
    def send(self, order, **changes):
        data={'token':make_token(order.reference),'item':order.items.first().pk,'quantity':1,'kind':'RETURN','reason':'CHANGE_MIND','description':'Please review this item'}
        data.update(changes)
        return self.client.post(self.url(order), data)
    def test_delivery_timestamp_and_snapshot_survive_changes(self):
        order=self.order()
        original=order.consumer_policy.copy()
        ConsumerPolicy.objects.filter(pk=1).update(days=20, body_ar='Changed policy')
        order.refresh_from_db()
        self.assertIsNotNone(order.delivered_at)
        self.assertEqual(order.consumer_policy, original)
        result=self.client.get(self.url(order),{'token':make_token(order.reference)})
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.json()['policy']['days'],15)
        self.assertIn('no-store',result['Cache-Control'])
    def test_invalid_token_and_foreign_item_are_rejected(self):
        order=self.order(); other=self.order()
        self.assertEqual(self.send(order,token=make_token(other.reference)).status_code,404)
        self.assertEqual(self.send(order,item=other.items.first().pk).status_code,400)
        self.assertEqual(self.send(order,quantity=3).status_code,400)
        self.assertEqual(ReturnRequest.objects.count(),0)
    def test_only_delivered_and_no_duplicate_open_requests(self):
        order=self.order(False)
        self.assertEqual(self.send(order).status_code,400)
        order.fulfillment_status='DELIVERED'; order.save()
        self.assertEqual(self.send(order).status_code,201)
        self.assertEqual(self.send(order).status_code,400)
        order.refresh_from_db()
        self.assertEqual(order.payment_status,'PENDING')
        self.assertEqual(order.fulfillment_status,'DELIVERED')
    def test_deadline_blocks_change_of_mind_but_not_defects(self):
        order=self.order()
        Order.objects.filter(pk=order.pk).update(delivered_at=timezone.now()-timedelta(days=16))
        info=self.client.get(self.url(order),{'token':make_token(order.reference)}).json()
        self.assertTrue(info['ordinary_expired'])
        self.assertEqual(self.send(order).status_code,400)
        self.assertEqual(self.send(order,reason='DEFECT').status_code,201)
    def test_photo_is_validated_and_private(self):
        order=self.order()
        image=BytesIO(); Image.new('RGB',(10,10)).save(image,format='PNG')
        result=self.send(order,photo=SimpleUploadedFile('issue.png',image.getvalue(),content_type='image/png'))
        self.assertEqual(result.status_code,201)
        record=ReturnRequest.objects.get()
        self.assertTrue(bytes(record.photo).startswith(b'\xff\xd8'))
        response=self.client.get(self.url(order),{'token':make_token(order.reference)})
        self.assertNotIn('photo',response.json()['requests'][0])
    def test_dashboard_forms_and_customer_status(self):
        order=self.order(); self.send(order)
        record=ReturnRequest.objects.get()
        user=get_user_model().objects.create_superuser('protection-admin',password='test-only-password')
        self.client.force_login(user)
        for model, pk in [('returnrequest',record.pk),('consumerpolicy',1),('order',order.pk)]:
            response=self.client.get(reverse(f'admin:orders_{model}_change',args=[pk]))
            self.assertEqual(response.status_code,200)
        record.status='REVIEW'; record.customer_message='We will contact you'; record.save()
        response=self.client.get(self.url(order),{'token':make_token(order.reference)})
        self.assertEqual(response.json()['requests'][0]['customer_message'],'We will contact you')
    def test_inspection_starts_disabled(self):
        self.assertFalse(self.client.get(reverse('orders:consumer-protection')).json()['inspection'])

    def test_old_delivery_date_is_not_invented_when_notes_change(self):
        order=self.order(False)
        Order.objects.filter(pk=order.pk).update(fulfillment_status='DELIVERED')
        order.refresh_from_db()
        order.internal_notes='Reviewed old order'
        order.save()
        order.refresh_from_db()
        self.assertIsNone(order.delivered_at)
        self.assertEqual(self.send(order).status_code,201)
