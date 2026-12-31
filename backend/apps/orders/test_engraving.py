import io

import ezdxf
from PIL import Image
from django.test import SimpleTestCase
from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

from .engraving import STYLES, UnsupportedText, dxf_artwork, layout, png_proof
from .tests import OrderFixtures
from .models import Order, OrderItem
from apps.leads.models import QuoteRequest


class EngravingAdminTests(OrderFixtures, TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser('engraver', 'engraver@example.com', 'password')
        self.order = Order.objects.create(name='Test', phone='01000000000', governorate=self.cairo,
            city='Cairo', address_line1='Test', subtotal=100, shipping_fee=0, total=100, payment_method='COD')
        self.item = OrderItem.objects.create(order=self.order, product=self.product, qty=1, unit_price=100,
            personalization={'line1': 'أحمد محمد', 'style': 'classic'})

    def url(self, kind='png', item=None):
        return reverse('admin:orders_engraving_file', args=[self.order.pk, item or self.item.pk, kind])

    def test_private_downloads_validate_dimensions_and_item_ownership(self):
        self.assertEqual(self.client.get(self.url()).status_code, 302)
        self.client.force_login(self.admin)
        response = self.client.get(self.url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/png')
        self.assertIn('private', response['Cache-Control'])
        self.assertEqual(self.client.get(self.url('dxf')).status_code, 400)
        self.assertEqual(self.client.get(self.url(item=999999)).status_code, 404)
        self.item.engraving_width_mm, self.item.engraving_height_mm = 180, 50
        self.item.save()
        self.assertEqual(self.client.get(self.url('dxf')).status_code, 200)
        response = self.client.get(reverse('admin:orders_order_change', args=[self.order.pk]))
        self.assertContains(response, self.url('dxf'))

    def test_staff_without_order_permission_cannot_download(self):
        user = User.objects.create_user('unprivileged', is_staff=True)
        self.client.force_login(user)
        self.assertEqual(self.client.get(self.url()).status_code, 403)

    def test_order_list_downloads_are_per_item_and_preview_preserves_dimensions(self):
        self.client.force_login(self.admin)
        second = OrderItem.objects.create(order=self.order, product=self.product, qty=1, unit_price=100,
            personalization={'line1': 'Mona', 'style': 'classic'}, engraving_width_mm=180, engraving_height_mm=50)
        listing = reverse('admin:orders_order_changelist')
        response = self.client.get(listing)
        self.assertContains(response, self.url('png') + '?download=1')
        self.assertContains(response, self.url('dxf') + '?preview=1')
        self.assertContains(response, self.url('dxf', second.pk))
        self.assertNotContains(response, self.url('dxf', second.pk) + '?preview=1')
        preview = self.client.get(self.url('dxf') + '?preview=1')
        self.assertEqual(preview.status_code, 200)
        self.assertIn('PREVIEW-200x60mm-NOT-FOR-PRODUCTION', preview['Content-Disposition'])
        self.assertTrue(list(ezdxf.read(io.StringIO(preview.content.decode())).modelspace()))
        self.item.refresh_from_db()
        self.assertIsNone(self.item.engraving_width_mm)
        self.assertIsNone(self.item.engraving_height_mm)
        self.assertEqual(self.client.get(self.url('dxf')).status_code, 400)
        self.order.items.update(personalization={})
        response = self.client.get(listing)
        self.assertContains(response, 'لا يوجد تخصيص مسجّل')
        self.assertNotContains(response, self.url('png'))

    def test_quote_files_share_the_same_export(self):
        quote = QuoteRequest.objects.create(name='Test', phone='01000000000', request_kind='personalization',
            request_details={'line1': 'Ahmed', 'style': 'classic'})
        self.client.force_login(self.admin)
        url = lambda kind: reverse('admin:leads_engraving_file', args=[quote.pk, kind])
        self.assertEqual(self.client.get(url('png')).status_code, 200)
        self.assertEqual(self.client.get(url('dxf')).status_code, 400)
        listing = reverse('admin:leads_quoterequest_changelist')
        response = self.client.get(listing)
        self.assertContains(response, url('png'))
        self.assertContains(response, url('dxf') + '?preview=1')
        self.assertContains(response, reverse('admin:leads_quoterequest_change', args=[quote.pk]) + '#id_engraving_width_mm')
        self.assertContains(response, 'تنزيل DXF تجريبي')
        preview = self.client.get(url('dxf') + '?preview=1')
        self.assertEqual(preview.status_code, 200)
        self.assertIn('PREVIEW-200x60mm-NOT-FOR-PRODUCTION', preview['Content-Disposition'])
        self.assertTrue(list(ezdxf.read(io.StringIO(preview.content.decode())).modelspace()))
        quote.refresh_from_db()
        self.assertIsNone(quote.engraving_width_mm)
        self.assertIsNone(quote.engraving_height_mm)
        quote.engraving_width_mm, quote.engraving_height_mm = 180, 50
        quote.save()
        self.assertEqual(self.client.get(url('dxf')).status_code, 200)
        response = self.client.get(listing)
        self.assertContains(response, url('png'))
        self.assertContains(response, url('dxf'))
        self.assertNotContains(response, 'تنزيل DXF تجريبي')
        export = self.client.get(url('dxf') + '?preview=1')
        self.assertNotIn('PREVIEW', export['Content-Disposition'])


class EngravingArtworkTests(SimpleTestCase):
    def test_compatible_fonts_fit_work_area_and_unsupported_exports_fail(self):
        arabic_only = {'af-jeddah', 'diwani-letter', 'b-zar', 'alahram', 'al-hor',
                       'al-homam', 'aga-sindibad', 'aga-abasan'}
        for style in STYLES:
            for name in ['أحمد محمد', 'Ahmed Mohamed', 'د. Ahmed 123']:
                with self.subTest(style=style, name=name):
                    details = {'line1': name, 'line2': 'المدير التنفيذي', 'style': style}
                    if style == 'mcs-topaz' or (style in arabic_only and 'Ahmed' in name):
                        with self.assertRaises(UnsupportedText):
                            layout(details, 180, 50)
                        continue
                    glyphs = layout(details, 180, 50)
                    points = [p for g in glyphs for c in g for p in c]
                    self.assertTrue(points)
                    self.assertTrue(all(0 <= x <= 180 and 0 <= y <= 50 for x, y in points))


    def test_picker_uses_name_and_title_without_switching_fonts(self):
        url = reverse('orders:engraving-fonts')
        styles = ['af-jeddah', 'tahoma', 'arial-unicode', 'mcs-topaz']
        for name, title, expected in [
            ('أحمد محمد', '', styles[:3]),
            ('Ahmed Mohamed', '', styles[1:3]),
            ('أحمد محمد', 'CEO', styles[1:3]),
            ('د. Ahmed 123', '', styles[1:3]),
            ('😀', '', []),
        ]:
            with self.subTest(name=name, title=title):
                response = self.client.post(url, {'line1': name, 'line2': title, 'styles': styles},
                                            content_type='application/json')
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()['styles'], expected)
                self.assertIn('no-store', response['Cache-Control'])
        for bad in (['unknown'], [{}], []):
            self.assertEqual(self.client.post(url, {'styles': bad}, content_type='application/json').status_code, 400)

    def test_dxf_is_closed_millimetre_geometry_and_png_is_transparent(self):
        details = {'line1': 'أحمد محمد', 'line2': 'CEO', 'style': 'classic', 'engraving': 'silver'}
        drawing = ezdxf.read(io.StringIO(dxf_artwork(details, 180, 50).decode()))
        self.assertEqual(drawing.units, ezdxf.units.MM)
        entities = list(drawing.modelspace())
        self.assertTrue(entities)
        self.assertTrue(all(e.dxftype() == 'LWPOLYLINE' and e.closed for e in entities))
        self.assertFalse(drawing.audit().has_errors)
        image = Image.open(io.BytesIO(png_proof(details, 180, 50)))
        self.assertEqual(image.mode, 'RGBA')
        self.assertEqual(image.getchannel('A').getextrema(), (0, 255))

    def test_dxf_requires_real_dimensions(self):
        for width, height in [(0, 50), (180, 0), (-1, 50), (1001, 50)]:
            with self.assertRaises(ValueError):
                dxf_artwork({'line1': 'Ahmed'}, width, height)

    def test_unknown_font_and_unsupported_characters_fail_validation(self):
        for details in [{'line1': 'Ahmed', 'style': '../font'}, {'line1': '😀'}]:
            with self.assertRaises(ValueError):
                layout(details, 180, 50)
