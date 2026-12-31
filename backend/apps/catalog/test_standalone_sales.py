from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.orders.serializers import OrderItemInputSerializer
from .models import Collection, Finish, Product, ProductType, SetComponent
from .test_admin_persistence import values


class StandaloneSalesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        collection = Collection.objects.create(slug='standalone-test', name='Test')
        kind = ProductType.objects.create(slug='boxes', name='Boxes')
        base = dict(collection=collection, product_type=kind, price_egp=100, show_price=True, is_purchasable=True)
        cls.piece = Product.objects.create(slug='set-piece', name='Set piece', **base)
        cls.single = Product.objects.create(slug='single', name='Single', sold_individually=True, **base)
        cls.full = Product.objects.create(slug='full', name='Full set', is_full_set=True, **base)
        SetComponent.objects.create(set=cls.full, piece=cls.piece)
        cls.admin = get_user_model().objects.create_superuser('standalone-admin', password='test-password')

    def listing(self):
        response = self.client.get(reverse('catalog:product-list'), {'standalone_only': '1', 'pieces_only': '1'})
        self.assertEqual(response.status_code, 200)
        return {p['slug'] for p in response.json()['results']}

    def test_filter_and_toggle_preserve_set_contents(self):
        self.assertEqual(self.listing(), {'single'})
        self.piece.sold_individually = True
        self.piece.save(update_fields=['sold_individually'])
        self.assertEqual(self.listing(), {'single', 'set-piece'})
        self.piece.sold_individually = False
        self.piece.save(update_fields=['sold_individually'])
        self.assertEqual(self.listing(), {'single'})
        detail = self.client.get(reverse('catalog:product-detail', args=['full'])).json()
        self.assertEqual([p['slug'] for p in detail['components']], ['set-piece'])
        self.assertFalse(detail['components'][0]['is_purchasable'])
        self.assertTrue(self.piece.is_active)

    def test_checkout_rejects_set_only_piece_but_accepts_full_set_and_single(self):
        for product, accepted in [(self.piece, False), (self.single, True), (self.full, True)]:
            serializer = OrderItemInputSerializer(data={'product': product.slug, 'qty': 1})
            self.assertEqual(serializer.is_valid(), accepted, serializer.errors)

    def test_explicit_color_group_is_one_card_with_independent_order_variants(self):
        gold = Finish.objects.create(slug='gold-test', name='Gold', swatch_hex='#aa8833')
        brown = Finish.objects.create(slug='brown-test', name='Brown', swatch_hex='#663311')
        self.single.variant_group = 'same-nameplate'
        self.single.save(update_fields=['variant_group'])
        self.single.finishes.add(gold)
        other = Product.objects.create(
            slug='other-color', name='Single', variant_group='same-nameplate',
            collection=self.single.collection, product_type=self.single.product_type,
            sold_individually=True, price_egp=200, show_price=True, is_purchasable=True,
        )
        other.finishes.add(brown)
        url = reverse('catalog:product-list')
        query = {'standalone_only': '1', 'group_colors': '1'}
        result = self.client.get(url, query).json()
        self.assertEqual(result['count'], 1)
        self.assertEqual({x['slug'] for x in result['results'][0]['color_variants']}, {'single', 'other-color'})
        filtered = self.client.get(url, {**query, 'finish': brown.slug}).json()
        self.assertEqual(filtered['results'][0]['slug'], 'other-color')
        order = OrderItemInputSerializer(data={'product': other.slug, 'finish': brown.slug, 'qty': 1})
        self.assertTrue(order.is_valid(), order.errors)
        self.assertEqual(order.validated_data['product'].pk, other.pk)
        other.sold_individually = False
        other.save(update_fields=['sold_individually'])
        result = self.client.get(url, query).json()
        self.assertEqual([x['slug'] for x in result['results'][0]['color_variants']], ['single'])

    def test_admin_can_enable_then_disable_without_deleting_piece(self):
        self.client.force_login(self.admin)
        url = reverse('admin:catalog_piece_change', args=[self.piece.pk])
        for enabled in [True, False]:
            response = self.client.get(url)
            form = response.context['adminform'].form
            self.assertIn('sold_individually', form.fields)
            payload = values(form)
            for inline in response.context['inline_admin_formsets']:
                payload.update(values(inline.formset.management_form))
                for item in inline.formset.forms:
                    payload.update(values(item))
            if enabled:
                payload['sold_individually'] = 'on'
            else:
                payload.pop('sold_individually', None)
            payload['_save'] = 'Save'
            saved = self.client.post(url, payload)
            self.assertEqual(saved.status_code, 302)
            self.piece.refresh_from_db()
            self.assertEqual(self.piece.sold_individually, enabled)
            self.assertEqual(self.piece.used_in_sets.count(), 1)
