import json
from datetime import timedelta
from io import BytesIO
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.core.roles import sync_roles
from apps.notifications.tasks import queue_quote_emails, send_sales_new_quote

from .admin import QuoteAttachmentInline, QuoteRequestAdmin
from .models import QuoteAttachment, QuoteRequest
from .request_details import ENGRAVING_STYLES, PersonalizationDetails


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "private": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
)
class DesignRequestTests(TestCase):
    def setUp(self):
        cache.clear()
        patcher = patch("apps.leads.views.queue_quote_emails")
        patcher.start()
        self.addCleanup(patcher.stop)

    def payload(self, kind="personalization"):
        return {
            "name": "Test Customer",
            "phone": "+201001234567",
            "email": "test@example.com",
            "country": "EG",
            "organization": "Test Organization",
            "request_kind": kind,
            "privacy_consent": True,
            "request_details": (
                {
                    "line1": "Test Name",
                    "line2": "Director",
                    "style": "classic",
                    "base_finish": "walnut",
                }
                if kind == "personalization"
                else {
                    "job_title": "Director",
                    "city": "Cairo",
                    "offices": 4,
                    "customization": "logo",
                    "required_date": (timezone.localdate() + timedelta(days=7)).isoformat(),
                }
            ),
        }

    def post(self, data):
        return self.client.post(
            reverse("leads:quote-create"), data, content_type="application/json"
        )

    def image(self):
        stream = BytesIO()
        Image.new("RGB", (3, 3)).save(stream, format="PNG")
        return SimpleUploadedFile("logo.png", stream.getvalue(), content_type="image/png")

    def test_personalization_is_persisted_with_reference(self):
        response = self.post(self.payload())
        self.assertEqual(response.status_code, 201, response.content)
        quote = QuoteRequest.objects.get(reference=response.json()["reference"])
        self.assertEqual(quote.personalization["line1"], "Test Name")
        self.assertEqual(quote.request_details, quote.personalization)

    def test_full_nameplate_preview_is_saved_alongside_three_logo_files(self):
        data = self.payload()
        data['request_details'] = json.dumps(data['request_details'])
        data['files'] = [self.image(), self.image(), self.image()]
        data['personalization_preview'] = self.image()
        expected = data['personalization_preview'].read()
        data['personalization_preview'].seek(0)
        response = self.client.post(reverse('leads:quote-create'), data)
        self.assertEqual(response.status_code, 201, response.content)
        quote = QuoteRequest.objects.get(reference=response.json()['reference'])
        self.assertEqual(quote.attachments.count(), 3)
        self.assertTrue(quote.personalization_preview)
        self.client.force_login(User.objects.create_superuser('full-proof-admin', 'admin@example.com', 'test-password'))
        response = self.client.get(reverse('leads:preview-download', args=[quote.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b''.join(response.streaming_content), expected)
        self.assertIn('full-nameplate.png', response['Content-Disposition'])

    def test_full_preview_rejects_non_png_and_corrupt_images(self):
        for file in [SimpleUploadedFile('bad.png', b'not an image', content_type='image/png'),
                     SimpleUploadedFile('document.pdf', b'%PDF-1.7', content_type='application/pdf')]:
            data = self.payload()
            data['request_details'] = json.dumps(data['request_details'])
            data['personalization_preview'] = file
            response = self.client.post(reverse('leads:quote-create'), data)
            self.assertEqual(response.status_code, 400)

    def test_purchase_with_logo_reaches_admin_and_both_engraving_exports(self):
        from apps.catalog.models import Collection, Finish, Product, ProductType, SetComponent
        collection = Collection.objects.create(slug='purchase-test', name_ar='طقم اختبار')
        finish = Finish.objects.create(slug='brown', name_ar='بني', swatch_hex='#442211')
        set_type = ProductType.objects.create(slug='sets', name_ar='أطقم')
        plate_type = ProductType.objects.create(slug='nameplates', name_ar='لوحات')
        product = Product.objects.create(slug='purchase-set', name_ar='طقم اختبار الشراء', collection=collection,
            product_type=set_type, is_full_set=True, is_personalizable=True)
        plate = Product.objects.create(slug='purchase-plate', name_ar='لوحة الطقم', collection=collection,
            product_type=plate_type, is_personalizable=True)
        SetComponent.objects.create(set=product, piece=plate)
        product.finishes.add(finish)
        data = self.payload()
        data.update(product=product.slug, finish=finish.slug, quantity=2)
        data['request_details'].update(intent='purchase', mode='logo', line1='أحمد محمد',
            line2='المدير التنفيذي', engraving='silver', nameplate_product=plate.slug,
            notes='الشعار أعلى الاسم', style_name='نسخ كلاسيكي')
        data['request_details'] = json.dumps(data['request_details'])
        data['files'] = [self.image()]
        response = self.client.post(reverse('leads:quote-create'), data)
        self.assertEqual(response.status_code, 201, response.content)
        request = QuoteRequest.objects.get(reference=response.json()['reference'])
        self.assertEqual(request.product, product)
        self.assertEqual(request.quantity, 2)
        self.assertEqual(request.personalization['intent'], 'purchase')
        self.assertEqual(request.personalization['nameplate_product'], plate.slug)
        self.assertEqual(request.personalization['engraving'], 'silver')
        self.assertEqual(request.attachments.get().original_name, 'logo.png')
        request.engraving_width_mm, request.engraving_height_mm = 180, 50
        request.save()
        self.client.force_login(User.objects.create_superuser('purchase-admin', 'admin@example.com', 'test-password'))
        page = self.client.get(reverse('admin:leads_quoterequest_change', args=[request.pk]))
        self.assertContains(page, 'طلب شراء بالتخصيص')
        self.assertContains(page, 'أحمد محمد')
        self.assertContains(page, 'logo.png')
        for kind, mime in [('png', 'image/png'), ('dxf', 'application/dxf')]:
            url = reverse('admin:leads_engraving_file', args=[request.pk, kind])
            self.assertContains(page, url)
            export = self.client.get(url)
            self.assertEqual(export.status_code, 200)
            self.assertEqual(export['Content-Type'], mime)
            self.assertGreater(len(export.content), 100)

    def test_full_set_personalization_never_adds_a_fee(self):
        from decimal import Decimal
        from types import SimpleNamespace
        from apps.orders.services import price_lines
        product = SimpleNamespace(price_egp=Decimal('1500'), is_full_set=True)
        with patch('apps.orders.services.personalization_fee', return_value=Decimal('300')):
            lines, total = price_lines([{'product': product, 'qty': 2, 'personalization': {'line1': 'Ahmed'}}])
        self.assertEqual(lines[0]['unit_price'], Decimal('1500'))
        self.assertEqual(total, Decimal('3000'))

    def test_purchase_requires_selected_product(self):
        data = self.payload()
        data['request_details']['intent'] = 'purchase'
        self.assertEqual(self.post(data).status_code, 400)
        self.assertFalse(QuoteRequest.objects.exists())

    def test_original_plate_engraving_preserves_surface_and_color(self):
        for color in ('gold', 'silver', 'black'):
            with self.subTest(color=color):
                data = self.payload()
                data['request_details'].update(surface='original', engraving=color)
                response = self.post(data)
                self.assertEqual(response.status_code, 201, response.content)
                quote = QuoteRequest.objects.get(reference=response.json()['reference'])
                self.assertEqual(quote.personalization['surface'], 'original')
                self.assertEqual(quote.personalization['engraving'], color)
                self.assertEqual(quote.personalization['line1'], 'Test Name')

    def test_consent_and_valid_design_are_required(self):
        data = self.payload()
        data["privacy_consent"] = False
        self.assertEqual(self.post(data).status_code, 400)
        data["privacy_consent"] = True
        data["request_details"]["line1"] = " "
        self.assertEqual(self.post(data).status_code, 400)
        self.assertFalse(QuoteRequest.objects.exists())

    def test_engraving_styles_only_accept_supported_text(self):
        from apps.orders.engraving import STYLES
        self.assertEqual(set(ENGRAVING_STYLES), set(STYLES))
        for style in ENGRAVING_STYLES:
            with self.subTest(style=style):
                details = PersonalizationDetails(data={"line1": "Ahmed", "style": style})
                if style in {"af-jeddah", "diwani-letter", "b-zar", "mcs-topaz", "alahram",
                             "al-hor", "al-homam", "aga-sindibad", "aga-abasan"}:
                    self.assertFalse(details.is_valid())
                    self.assertIn("style", details.errors)
                    continue
                self.assertTrue(details.is_valid(), details.errors)
                self.assertEqual(details.validated_data["style"], style)

    def test_nameplate_reference_survives_submission_and_admin_display(self):
        data = self.payload()
        data['request_details'].update(
            nameplate_product='linora-nameplate',
            nameplate_image='/media/public/products/linora-nameplate/photo.webp',
            engraving='gold',
        )
        response = self.post(data)
        self.assertEqual(response.status_code, 201, response.content)
        quote = QuoteRequest.objects.get(reference=response.json()['reference'])
        for key in ('nameplate_product', 'nameplate_image', 'engraving'):
            self.assertEqual(quote.request_details[key], data['request_details'][key])
            self.assertEqual(quote.personalization[key], data['request_details'][key])
        manager = User.objects.create_superuser('plate-manager', 'admin@example.com', 'test-password')
        self.client.force_login(manager)
        response = self.client.get(reverse('admin:leads_quoterequest_change', args=[quote.pk]))
        self.assertContains(response, 'linora-nameplate')

    def test_lettering_finish_slug_and_file_only_modes(self):
        data = self.payload()
        data["request_details"].update(
            style="ruqaa", style_name="رقعة", base_finish="walnut-black", notes="Gold"
        )
        response = self.post(data)
        self.assertEqual(response.status_code, 201, response.content)
        details = QuoteRequest.objects.get().request_details
        self.assertEqual(
            (details["style"], details["style_name"], details["base_finish"], details["notes"]),
            ("ruqaa", "رقعة", "walnut-black", "Gold"),
        )
        logo = self.payload()
        logo["request_details"] = {"mode": "logo", "line1": "", "notes": "Our emblem"}
        self.assertEqual(self.post(logo).status_code, 201)
        unknown = self.payload()
        unknown["request_details"]["style"] = "comic-sans"
        self.assertEqual(self.post(unknown).status_code, 400)

    def test_corporate_date_and_contact_requirements(self):
        data = self.payload("corporate")
        data["request_details"]["required_date"] = timezone.localdate().isoformat()
        self.assertEqual(self.post(data).status_code, 400)
        data = self.payload("corporate")
        data["email"] = ""
        self.assertEqual(self.post(data).status_code, 400)
        data = self.payload("corporate")
        response = self.post(data)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(QuoteRequest.objects.get().request_details["offices"], 4)

    def test_multipart_keeps_details_and_private_file(self):
        data = self.payload()
        data["request_details"] = json.dumps(data["request_details"])
        data["files"] = [self.image()]
        response = self.client.post(reverse("leads:quote-create"), data)
        self.assertEqual(response.status_code, 201, response.content)
        attachment = QuoteAttachment.objects.get()
        self.assertEqual(attachment.original_name, "logo.png")
        self.assertEqual(attachment.quote.request_details["style"], "classic")
        self.assertTrue(attachment.file.storage.exists(attachment.file.name))
        self.assertEqual(
            self.client.get(reverse("leads:attachment-download", args=[attachment.pk])).status_code,
            302,
        )

    def test_fake_image_and_excess_files_are_rejected(self):
        for files in [
            [SimpleUploadedFile("fake.png", b"not an image", content_type="image/png")],
            [self.image() for _ in range(4)],
        ]:
            with self.subTest(count=len(files)):
                data = self.payload()
                data["request_details"] = json.dumps(data["request_details"])
                data["files"] = files
                self.assertEqual(
                    self.client.post(reverse("leads:quote-create"), data).status_code, 400
                )
        self.assertFalse(QuoteRequest.objects.exists())

    def test_svg_accepts_artwork_but_rejects_entity_declarations(self):
        for content, expected in [
            (b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0"/></svg>', 201),
            ('<!DOCTYPE svg [<!ENTITY x "unsafe">]><svg>&x;</svg>'.encode("utf-16"), 400),
        ]:
            with self.subTest(expected=expected):
                data = self.payload()
                data["request_details"] = json.dumps(data["request_details"])
                data["files"] = [
                    SimpleUploadedFile("logo.svg", content, content_type="image/svg+xml")
                ]
                response = self.client.post(reverse("leads:quote-create"), data)
                self.assertEqual(response.status_code, expected, response.content)

    def test_confidential_request_and_download_are_admin_only(self):
        admin_group, sales_group = sync_roles()
        sales = User.objects.create_user("sales-design", is_staff=True)
        sales.groups.add(sales_group)
        manager = User.objects.create_user("manager-design", is_staff=True)
        manager.groups.add(admin_group)
        data = self.payload("corporate")
        data["confidential"] = True
        self.assertEqual(self.post(data).status_code, 201)
        quote = QuoteRequest.objects.get()
        attachment = QuoteAttachment.objects.create(
            quote=quote, file=self.image(), original_name="logo.png"
        )
        url = reverse("leads:attachment-download", args=[attachment.pk])
        request = RequestFactory().get("/")
        model_admin = QuoteRequestAdmin(QuoteRequest, admin.site)
        inline = QuoteAttachmentInline(QuoteRequest, admin.site)
        request.user = sales
        self.assertFalse(model_admin.get_queryset(request).exists())
        self.assertFalse(inline.has_view_permission(request, quote))
        self.client.force_login(sales)
        self.assertEqual(self.client.get(url).status_code, 403)
        request.user = manager
        self.assertTrue(model_admin.get_queryset(request).exists())
        self.client.force_login(manager)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertEqual(response["Cache-Control"], "private, no-store")
        # Consume through the test client, which closes the file without dropping the
        # test transaction's DB connection (a bare response.close() would).
        self.assertTrue(b"".join(response.streaming_content))
        quote.confidential = False
        quote.save()
        request.user = sales
        self.assertTrue(inline.has_view_permission(request, quote))
        self.client.force_login(sales)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content))

    def test_confidential_request_never_queues_sales_email(self):
        data = self.payload("corporate")
        data["confidential"] = True
        self.post(data)
        quote = QuoteRequest.objects.get()
        with patch("apps.notifications.tasks.async_task") as enqueue:
            with self.captureOnCommitCallbacks(execute=True):
                queue_quote_emails(quote)
            self.assertEqual(enqueue.call_count, 1)
            self.assertEqual(
                enqueue.call_args.args[0], "apps.notifications.tasks.send_quote_received"
            )
        with patch("apps.notifications.tasks.send_templated") as send:
            self.assertEqual(send_sales_new_quote(quote.pk), 0)
            send.assert_not_called()
