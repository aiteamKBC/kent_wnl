from decimal import Decimal

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import RequestFactory

from .admin import SetComponentInline
from .component_forms import SetComponentForm
from .models import DeskSet, SetComponent
from .test_api import CatalogFixture


class ComponentPieceEditingTests(CatalogFixture):
    def form(self, **changes):
        component = SetComponent.objects.create(set=self.set14, piece=self.pad)
        data = {"set": self.set14.pk, "piece": self.pad.pk, "quantity": 1, "order": 0,
                "piece_price": "125.50", "piece_dimensions_ar": "20 × 10 سم", "piece_dimensions_en": "20 × 10 cm"}
        data.update(changes)
        form = SetComponentForm(data=data, instance=component)
        self.assertTrue(form.is_valid(), form.errors)
        return form

    def test_inline_updates_shared_piece_but_preserves_purchase_settings_and_set_price(self):
        old_price = self.set14.price_egp
        purchasable = self.pad.is_purchasable
        visible = self.pad.show_price
        self.form().save()
        self.pad.refresh_from_db()
        self.set14.refresh_from_db()
        self.assertEqual(self.pad.price_egp, Decimal("125.50"))
        self.assertEqual(self.pad.dimensions_en, "20 × 10 cm")
        self.assertEqual(self.pad.dimensions_ar, "20 × 10 سم")
        self.assertEqual(self.pad.is_purchasable, purchasable)
        self.assertEqual(self.pad.show_price, visible)
        self.assertEqual(self.set14.price_egp, old_price)
        response = self.client.get(f"/api/products/{self.pad.slug}/?lang=en")
        self.assertEqual(response.json()["dimensions"], "20 × 10 cm")

    def test_commit_false_does_not_write_piece(self):
        old = self.pad.price_egp
        self.form().save(commit=False)
        self.pad.refresh_from_db()
        self.assertEqual(self.pad.price_egp, old)

    def test_fields_disabled_without_piece_edit_permission(self):
        request = RequestFactory().get('/admin/')
        request.user = get_user_model().objects.create_user('set-only', is_staff=True)
        inline = SetComponentInline(DeskSet, admin.site)
        formset = inline.get_formset(request, self.set14)
        form = formset.form()
        self.assertTrue(all(form.fields[name].disabled for name in form.shared_fields))
