"""Admin sections own their forms; shared tools never hide inventory."""
from collections import Counter

from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.admin.utils import flatten_fieldsets
from django.test import RequestFactory, SimpleTestCase
from django.urls import resolve, reverse

from .models import CrystalProduct, DeskSet, Piece, Product
from .test_api import CatalogFixture


class SectionConfigurationTests(SimpleTestCase):
    def test_no_cross_category_product_tabs_or_mixed_content_tabs(self):
        for group in settings.UNFOLD_TABS:
            models = set(group["models"])
            self.assertFalse(models & {"catalog.deskset", "catalog.piece", "catalog.crystalproduct", "catalog.pricestock"})
            if "core.homesection" in models:
                self.assertEqual(models, {"core.homesection", "core.homepage"})
            if "core.page" in models:
                self.assertEqual(models, {"core.page", "core.mediaslot", "core.truststat"})
        links = [str(item["link"]) for group in settings.UNFOLD_NAVIGATION for item in group["items"]]
        self.assertEqual(len(links), len(set(links)))


class SectionInventoryTests(CatalogFixture):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.user = get_user_model().objects.create_superuser("section-admin", password="test-only-password")

    def setUp(self):
        self.client.force_login(self.user)

    def test_inventory_includes_unpublished_and_standalone_products(self):
        Product.objects.filter(pk=self.set14.pk).update(is_active=False)
        self.pad.used_in_sets.all().delete()
        for model, expected in [("deskset", True), ("piece", False)]:
            response = self.client.get(reverse(f"admin:catalog_{model}_changelist"))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                {p.pk for p in response.context["cl"].result_list},
                set(Product.objects.filter(is_full_set=expected, is_archived=False).values_list("pk", flat=True)),
            )

    def test_registered_business_forms_do_not_repeat_fields(self):
        request = RequestFactory().get("/admin/")
        request.resolver_match = resolve("/admin/")
        request.user = self.user
        for model, model_admin in admin.site._registry.items():
            if model._meta.app_label not in {"catalog", "core", "orders", "leads", "reviews"}:
                continue
            with self.subTest(model=model._meta.label_lower):
                counts = Counter(flatten_fieldsets(model_admin.get_fieldsets(request)))
                self.assertEqual({name: n for name, n in counts.items() if n > 1}, {})
                # Invalid or stale translated field names must not break real forms.
                model_admin.get_form(request)

    def test_product_forms_keep_their_own_price_stock_and_measurements(self):
        request = RequestFactory().get("/admin/")
        request.user = self.user
        for model in [DeskSet, Piece, CrystalProduct]:
            fields = flatten_fieldsets(admin.site._registry[model].get_fieldsets(request))
            with self.subTest(model=model._meta.label_lower):
                for field in ["show_price", "track_stock", "stock_quantity", "dimensions_ar", "dimensions_en", "is_active"]:
                    self.assertIn(field, fields)
                self.assertIn("price" if model is CrystalProduct else "price_egp", fields)
        self.assertNotIn("is_purchasable", flatten_fieldsets(admin.site._registry[CrystalProduct].get_fieldsets(request)))
