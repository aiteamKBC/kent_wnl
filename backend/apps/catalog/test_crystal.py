from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import RequestFactory, TestCase, override_settings

from .models import CrystalImage, CrystalProduct, Product


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
)
class CrystalAdminTests(TestCase):
    def setUp(self):
        self.piece = CrystalProduct.objects.create(name_ar="ساعة", slug="clock", color="gold", cover="crystal/cover.jpg", is_featured=True)
        self.image = CrystalImage.objects.create(product=self.piece, image="crystal/detail.jpg")
        CrystalImage.objects.create(product=self.piece, image="crystal/hidden.jpg", is_visible=False)

    def test_api_respects_admin_visibility_price_and_images(self):
        result = self.client.get("/api/crystal/")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(len(result.json()), 1)
        self.assertIsNone(result.json()[0]["price"])
        self.assertEqual(len(result.json()[0]["images"]), 1)
        self.assertIn("no-store", result["Cache-Control"])
        self.piece.price = 1250
        self.piece.is_featured = False
        self.piece.save()
        item = self.client.get("/api/crystal/").json()[0]
        self.assertEqual(item["price"], 1250)
        self.assertFalse(item["featured"])
        self.piece.is_active = False
        self.piece.save()
        self.assertEqual(self.client.get("/api/crystal/").json(), [])
        self.assertEqual(Product.objects.count(), 0)

    def test_prices_cannot_be_negative(self):
        self.piece.price = -1
        with self.assertRaises(ValidationError):
            self.piece.full_clean()

    def test_separate_admin_edit_fields_and_permissions(self):
        user = get_user_model().objects.create_superuser(username="crystal-admin", password=None)
        self.client.force_login(user)
        listing = self.client.get("/admin/catalog/crystalproduct/")
        self.assertEqual(listing.status_code, 200)
        edit = self.client.get(f"/admin/catalog/crystalproduct/{self.piece.pk}/change/")
        self.assertEqual(edit.status_code, 200)
        for name in ["price", "cover", "is_purchasable", "model_3d", "is_active", "is_featured", "description_ar", "images-TOTAL_FORMS"]:
            self.assertContains(edit, f'name="{name}"')
        request = RequestFactory().get("/")
        request.user = get_user_model().objects.create_user(username="viewer", is_staff=True)
        self.assertFalse(admin.site._registry[CrystalProduct].has_change_permission(request))
    def test_admin_save_updates_public_price_and_hides_gallery_image(self):
        user = get_user_model().objects.create_superuser(username="editor", password=None)
        self.client.force_login(user)
        images = list(self.piece.images.all())
        payload = {
            "name_ar": self.piece.name_ar, "name_en": "Clock", "slug": self.piece.slug,
            "description_ar": "وصف من الأدمن", "description_en": "Admin description",
            "color": "gold", "price": "1750.00", "is_active": "on", "order": "0",
            "show_price": "on", "track_stock": "on", "stock_quantity": "0",
            "dimensions_ar": "٢٠ × ١٠ سم", "dimensions_en": "20 x 10 cm",
            "materials_ar": "كريستال", "materials_en": "Crystal",
            "care_ar": "قطعة قماش ناعمة", "care_en": "Soft cloth",
            "images-TOTAL_FORMS": "2", "images-INITIAL_FORMS": "2",
            "images-MIN_NUM_FORMS": "0", "images-MAX_NUM_FORMS": "1000", "_save": "Save",
        }
        for i, image in enumerate(images):
            payload.update({f"images-{i}-id": str(image.pk), f"images-{i}-product": str(self.piece.pk), f"images-{i}-caption": "", f"images-{i}-order": str(i)})
        response = self.client.post(f"/admin/catalog/crystalproduct/{self.piece.pk}/change/", payload)
        self.assertEqual(response.status_code, 302)
        data = self.client.get("/api/crystal/").json()[0]
        self.assertEqual(data["price"], 1750)
        self.assertEqual(data["description"]["en"], "Admin description")
        self.assertFalse(data["featured"])
        self.assertEqual(data["images"], [])
        self.assertFalse(data["in_stock"])
        self.assertEqual(data["stock_left"], 0)
        self.assertEqual(data["dimensions"]["en"], "20 x 10 cm")
        self.assertEqual(data["materials"]["en"], "Crystal")
        self.assertEqual(data["care"]["en"], "Soft cloth")
