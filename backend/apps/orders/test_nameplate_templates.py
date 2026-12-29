import io

import ezdxf
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from ezdxf import bbox
from PIL import Image, ImageDraw

from apps.catalog.models import Product, ProductType, SetComponent
from apps.leads.models import QuoteAttachment, QuoteRequest

from .models import Order, OrderItem
from .nameplate_templates import (
    TEMPLATE_DIR,
    TEMPLATES,
    _bitmap_contours,
    full_dxf,
    full_png,
    logo_contours,
    selected_template,
)
from .tests import OrderFixtures

DETAILS = {
    "line1": "حبيبة حلمي",
    "line2": "المدير التنفيذي",
    "style": "classic",
    "engraving": "black",
}


class TemplateGeometryTests(SimpleTestCase):
    def test_every_template_preserves_original_splines_and_adds_customer_text(self):
        for key, spec in TEMPLATES.items():
            with self.subTest(template=key):
                drawing = ezdxf.read(io.StringIO(full_dxf(key, DETAILS).decode()))
                self.assertEqual(drawing.units, ezdxf.units.MM)
                self.assertFalse(drawing.audit().has_errors)
                frame = drawing.modelspace().query("SPLINE")
                self.assertEqual(len(frame), spec["entities"])
                original = ezdxf.readfile(TEMPLATE_DIR / f"{key}.dxf")
                a, b = bbox.extents(frame), bbox.extents(original.modelspace())
                self.assertTrue(a.extmin.isclose(b.extmin))
                self.assertTrue(a.extmax.isclose(b.extmax))
                letters = drawing.modelspace().query('LWPOLYLINE[layer=="CUSTOMER_TEXT"]')
                self.assertTrue(letters)
                area = bbox.extents(letters)
                left, bottom, width, height = spec["text_area_mm"]
                self.assertGreaterEqual(area.extmin.x, left)
                self.assertLessEqual(area.extmax.x, left + width)
                self.assertGreaterEqual(area.extmin.y, bottom - 0.001)
                self.assertLessEqual(area.extmax.y, bottom + height + 0.001)
                self.assertFalse(drawing.modelspace().query("TEXT MTEXT IMAGE"))

    def test_unknown_template_cannot_export_a_guessed_nameplate(self):
        for key in (None, "", "../velora"):
            with self.assertRaises(ValueError):
                full_dxf(key, DETAILS)

    def test_raster_logo_preserves_hole_and_fits_inside_its_area(self):
        image = Image.new("RGBA", (80, 80), (255, 255, 255, 0))
        draw = ImageDraw.Draw(image)
        draw.rectangle((10, 10, 69, 69), fill=(255, 255, 255, 255))
        draw.rectangle((25, 25, 54, 54), fill=(0, 0, 0, 0))
        contours = _bitmap_contours(image)
        self.assertEqual(len(contours), 2)
        raw = io.BytesIO()
        image.save(raw, "PNG")
        drawing = ezdxf.read(
            io.StringIO(
                full_dxf("velora", DETAILS, [(ContentFile(raw.getvalue()), "logo.png")]).decode()
            )
        )
        logos = drawing.modelspace().query('LWPOLYLINE[layer=="CUSTOMER_LOGO"]')
        self.assertEqual(len(logos), 2)
        self.assertTrue(all(entity.closed for entity in logos))
        left, bottom, width, height = TEMPLATES["velora"]["text_area_mm"]
        area = bbox.extents(logos)
        self.assertGreaterEqual(area.extmin.x, left)
        self.assertLessEqual(area.extmax.x, left + width * 0.23 + 0.001)
        self.assertGreaterEqual(area.extmin.y, bottom)
        self.assertLessEqual(area.extmax.y, bottom + height + 0.001)

    def test_svg_logo_exports_vectors_and_png_contains_complete_design(self):
        svg = b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0H30V30H0Z M10 10H20V20H10Z"/></svg>'
        logos = [(ContentFile(svg), "logo.svg")]
        drawing = ezdxf.read(io.StringIO(full_dxf("velora", DETAILS, logos).decode()))
        self.assertEqual(len(drawing.modelspace().query('LWPOLYLINE[layer=="CUSTOMER_LOGO"]')), 2)
        proof = Image.open(
            io.BytesIO(full_png("velora", DETAILS, [(ContentFile(svg), "logo.svg")]))
        )
        self.assertEqual(proof.format, "PNG")
        self.assertGreater(proof.width, 1000)
        self.assertLess(proof.convert("L").getextrema()[0], 50)

    def test_unsupported_or_active_svg_does_not_silently_drop_the_logo(self):
        for data, name in [
            (b"%PDF-1.4", "logo.pdf"),
            (b'<svg><image href="https://example.com/logo.png"/></svg>', "logo.svg"),
            (b"<svg><script>alert(1)</script></svg>", "logo.svg"),
            (b"<broken", "logo.svg"),
        ]:
            with self.subTest(name=name, data=data), self.assertRaises(ValueError):
                logo_contours(ContentFile(data), name)


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "private": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
)
class FullTemplateAdminTests(OrderFixtures, TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            "template-admin", "admin@example.com", "test-password"
        )
        self.product.engraving_template = "velora"
        self.product.save()
        self.quote = QuoteRequest.objects.create(
            name="Test",
            phone="12345678",
            country="EG",
            product=self.product,
            request_kind="personalization",
            request_details=DETAILS,
        )

    def url(self, kind):
        return reverse("admin:leads_engraving_file", args=[self.quote.pk, kind])

    def test_full_downloads_include_template_and_customer_logo_without_placeholder_dimensions(self):
        svg = ContentFile(b'<svg><path d="M0 0H20V20H0Z"/></svg>', name="logo.svg")
        QuoteAttachment.objects.create(quote=self.quote, file=svg, original_name="logo.svg")
        self.assertEqual(self.client.get(self.url("full-dxf")).status_code, 302)
        self.client.force_login(self.admin)
        for kind, mime in [("full-dxf", "application/dxf"), ("full-png", "image/png")]:
            response = self.client.get(self.url(kind))
            self.assertEqual(response.status_code, 200, response.content[:200])
            self.assertEqual(response["Content-Type"], mime)
            self.assertIn("full-nameplate", response["Content-Disposition"])
            self.assertNotIn("PREVIEW", response["Content-Disposition"])
        drawing = ezdxf.read(io.StringIO(self.client.get(self.url("full-dxf")).content.decode()))
        self.assertTrue(drawing.modelspace().query("SPLINE"))
        self.assertTrue(drawing.modelspace().query('LWPOLYLINE[layer=="CUSTOMER_LOGO"]'))
        self.quote.refresh_from_db()
        self.assertIsNone(self.quote.engraving_width_mm)
        listing = self.client.get(reverse("admin:leads_quoterequest_changelist"))
        self.assertContains(listing, self.url("full-dxf"))

    def test_unmapped_products_do_not_fall_back_to_an_unrelated_template(self):
        self.product.engraving_template = ""
        self.product.save()
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(self.url("full-dxf")).status_code, 400)

    def test_order_download_uses_the_recorded_template(self):
        order = Order.objects.create(
            name="Test",
            phone="12345678",
            governorate=self.cairo,
            city="Cairo",
            address_line1="Test",
            subtotal=100,
            total=100,
            shipping_fee=0,
            payment_method="COD",
        )
        item = OrderItem.objects.create(
            order=order,
            product=self.product,
            qty=1,
            unit_price=100,
            personalization={**DETAILS, "engraving_template": "lilac-9"},
        )
        self.client.force_login(self.admin)
        url = reverse("admin:orders_engraving_file", args=[order.pk, item.pk, "full-dxf"])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("lilac-9", response["Content-Disposition"])
        page = self.client.get(reverse("admin:orders_order_changelist"))
        self.assertContains(page, url)

    def test_mapping_follows_selected_set_nameplate_and_explicit_admin_choice(self):
        plate_type = ProductType.objects.create(slug="nameplates", name_ar="لوحات")
        plate = Product.objects.create(
            slug="velora-nameplate",
            name_ar="فلورا",
            collection=self.collection,
            product_type=plate_type,
        )
        self.product.is_full_set = True
        self.product.engraving_template = ""
        self.product.save()
        SetComponent.objects.create(set=self.product, piece=plate)
        self.assertEqual(selected_template(self.product, {}), "velora")
        self.product.engraving_template = "cardian"
        self.assertEqual(selected_template(self.product, {}), "cardian")
        self.assertEqual(
            selected_template(self.product, {"engraving_template": "roseta"}), "roseta"
        )
