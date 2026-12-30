"""Crystal checkout shares pricing, stock and order status with regular products."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import translation

from apps.catalog.models import CrystalProduct
from apps.catalog.test_3d import uploaded_glb
from .models import Order, OrderItem
from .serializers import OrderCreateSerializer, OrderItemStatusSerializer
from .services import OutOfStock, create_order, release_stock, reserve_stock
from .tests import OrderFixtures
from .paymob import _items


class CrystalOrderTests(OrderFixtures, TestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.crystal = CrystalProduct.objects.create(
            slug=cls.product.slug, name_ar="كريستال", name_en="Crystal",
            color="gold", price=Decimal("200"), is_purchasable=True,
            track_stock=True, stock_quantity=5,
        )
        cls.product.track_stock = True
        cls.product.stock_quantity = 8
        cls.product.save()

    def mixed_payload(self):
        return self.payload(items=[
            {"product": self.product.slug, "qty": 1},
            {"kind": "crystal", "product": self.crystal.slug, "qty": 2, "unit_price": 1},
        ])

    def test_mixed_checkout_notifications_and_status(self):
        response = self.post(self.mixed_payload())
        self.assertEqual(response.status_code, 201, response.content)
        order = Order.objects.get()
        self.assertEqual(order.subtotal, Decimal("1650"))
        self.crystal.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(self.crystal.stock_quantity, 3)
        self.assertEqual(self.product.stock_quantity, 7)
        with translation.override("en"):
            items = OrderItemStatusSerializer(order.items.all(), many=True).data
        self.assertEqual([i["kind"] for i in items], ["product", "crystal"])
        self.assertEqual(items[1]["name"], "Crystal")
        self.assertEqual(items[1]["unit_price"], "200.00")
        payment_items = _items(order)
        self.assertEqual(sum(i["amount"] for i in payment_items), int(order.total * 100))
        self.assertIn("Crystal", payment_items[1]["name"])
        release_stock(order)
        release_stock(order)
        self.crystal.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(self.crystal.stock_quantity, 5)
        self.assertEqual(self.product.stock_quantity, 8)
        reserve_stock(order)
        reserve_stock(order)
        self.crystal.refresh_from_db()
        self.assertEqual(self.crystal.stock_quantity, 3)

    def test_invalid_crystal_checkout_is_rejected(self):
        for changes in [dict(price=None), dict(show_price=False), dict(is_purchasable=False),
                        dict(is_active=False), dict(stock_quantity=0)]:
            with self.subTest(changes=changes):
                CrystalProduct.objects.filter(pk=self.crystal.pk).update(**changes)
                serializer = OrderCreateSerializer(data=self.mixed_payload())
                self.assertFalse(serializer.is_valid())
                CrystalProduct.objects.filter(pk=self.crystal.pk).update(
                    price=200, show_price=True, is_purchasable=True, is_active=True, stock_quantity=5,
                )

    def test_duplicate_crystal_lines_cannot_overdraw_stock_or_reserve_regular_stock(self):
        payload = self.mixed_payload()
        payload["items"] += [{"kind": "crystal", "product": self.crystal.slug, "qty": 4}]
        serializer = OrderCreateSerializer(data=payload)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        with self.assertRaises(OutOfStock):
            create_order(serializer.validated_data, "en")
        self.product.refresh_from_db()
        self.crystal.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 8)
        self.assertEqual(self.crystal.stock_quantity, 5)
        self.assertFalse(Order.objects.exists())

    def test_crystal_rejects_finish_and_personalization(self):
        for extra in [{"finish": "walnut"}, {"personalization": {"line1": "Name"}}]:
            payload = self.mixed_payload()
            payload["items"][1].update(extra)
            self.assertFalse(OrderCreateSerializer(data=payload).is_valid())

    def test_order_item_requires_exactly_one_catalog_item(self):
        serializer = OrderCreateSerializer(data=self.mixed_payload())
        self.assertTrue(serializer.is_valid(), serializer.errors)
        order = create_order(serializer.validated_data, "en")
        for fields in [{}, {"product": self.product, "crystal": self.crystal}]:
            with self.assertRaises(IntegrityError), transaction.atomic():
                OrderItem.objects.create(order=order, qty=1, unit_price=200, **fields)

    def test_crystal_model_uses_glb_validation(self):
        field = CrystalProduct._meta.get_field("model_3d")
        field.clean(uploaded_glb(), self.crystal)
        with self.assertRaises(ValidationError):
            field.clean(uploaded_glb(data=b"invalid"), self.crystal)
        self.assertEqual(field.generate_filename(self.crystal, "piece.glb").replace("\\", "/"),
                         f"crystal/{self.crystal.slug}/3d/piece.glb")

    def test_crystal_api_exposes_model_only_when_present(self):
        self.assertIsNone(self.client.get("/api/crystal/").json()[0]["model_3d"])
        self.crystal.model_3d = "crystal/piece/3d/piece.glb"
        self.crystal.save(update_fields=["model_3d"])
        item = self.client.get("/api/crystal/").json()[0]
        self.assertTrue(item["model_3d"].endswith("crystal/piece/3d/piece.glb"))
        self.assertTrue(item["is_purchasable"])
