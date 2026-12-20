from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import translation

from .models import Product, ProductType
from .price_stock_filters import PriceStockCategoryFilter
from .test_api import CatalogFixture


class PriceStockCategoryTests(CatalogFixture):
    def setUp(self):
        self.client.force_login(
            get_user_model().objects.create_superuser("prices", password="test")  # noqa: S106
        )
        self.url = reverse("admin:catalog_pricestock_changelist")

    def results(self, **params):
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200)
        return {p.pk for p in response.context["cl"].result_list}

    def test_categories_partition_inventory_without_changing_types(self):
        for key, _, label in PriceStockCategoryFilter.categories:
            if key in ("full-sets", "accessories"):
                continue
            product_type, _ = ProductType.objects.get_or_create(slug=key, defaults={"name": label})
            Product.objects.create(
                slug=f"new-{key}", name=label, collection=self.filora, product_type=product_type
            )
        tissue = Product.objects.create(
            slug="legacy-tissue-box", name="Tissue", collection=self.filora, product_type=self.boxes
        )
        pen_box = Product.objects.create(
            slug="legacy-pen-box", name="Pen box", collection=self.filora, product_type=self.boxes
        )
        original = dict(Product.objects.values_list("pk", "product_type_id"))
        seen = set()
        for key, _, _ in PriceStockCategoryFilter.categories:
            ids = self.results(kind=key)
            self.assertFalse(seen & ids, key)
            seen |= ids
        self.assertEqual(seen, set(original))
        self.assertIn(tissue.pk, self.results(kind="tissue-boxes"))
        self.assertIn(pen_box.pk, self.results(kind="pen-boxes"))
        self.assertIn(self.box.pk, self.results(kind="accessories"))
        self.assertEqual(original, dict(Product.objects.values_list("pk", "product_type_id")))

    def test_filter_combines_with_search_collection_stock_and_renders_options(self):
        Product.objects.filter(pk=self.pad.pk).update(track_stock=True, stock_quantity=2)
        self.assertEqual(
            self.results(
                kind="desk-pads", stock="low", collection__id__exact=self.filora.pk, q="desk-pad"
            ),
            {self.pad.pk},
        )
        self.assertEqual(self.results(kind="pens"), set())
        with translation.override("ar"):
            response = self.client.get(self.url)
            for _, label, _ in PriceStockCategoryFilter.categories:
                self.assertContains(response, label)
            self.assertContains(response, 'name="kind"')

    def test_filtered_save_only_changes_visible_product(self):
        url = self.url + "?kind=desk-pads"
        before = list(
            Product.objects.exclude(pk=self.pad.pk).values("pk", "price_egp", "stock_quantity")
        )
        response = self.client.post(
            url,
            {
                "form-TOTAL_FORMS": "1",
                "form-INITIAL_FORMS": "1",
                "form-0-id": str(self.pad.pk),
                "form-0-price_egp": "1500",
                "form-0-compare_at_price": "1800",
                "form-0-track_stock": "on",
                "form-0-stock_quantity": "4",
                "_save": "Save",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("kind=desk-pads", response.url)
        self.pad.refresh_from_db()
        self.assertEqual((self.pad.price_egp, self.pad.stock_quantity), (Decimal("1500"), 4))
        self.assertEqual(
            before,
            list(
                Product.objects.exclude(pk=self.pad.pk).values("pk", "price_egp", "stock_quantity")
            ),
        )
