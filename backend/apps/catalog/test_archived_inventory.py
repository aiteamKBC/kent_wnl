from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase

from .models import Collection, DeskSet, Piece, PriceStock, Product, ProductType, SetComponent


class ArchivedInventoryTests(TestCase):
    def test_archive_is_hidden_from_lists_but_preserves_records_and_relations(self):
        collection = Collection.objects.create(slug='current', name='Current')
        kind = ProductType.objects.create(slug='sets', name='Sets')
        current = Product.objects.create(slug='current-set', name='Current set', collection=collection, product_type=kind, is_full_set=True)
        old = Product.objects.create(slug='retired-set', name='Retired set', collection=collection, product_type=kind, is_full_set=True)
        piece = Product.objects.create(slug='retired-piece', name='Retired piece', collection=collection, product_type=kind)
        component = SetComponent.objects.create(set=old, piece=piece)
        Product.all_objects.filter(pk__in=[old.pk, piece.pk]).update(is_archived=True)
        self.assertEqual(list(Product.objects.all()), [current])
        self.assertEqual(Product.all_objects.count(), 3)
        self.assertEqual(SetComponent.objects.get(pk=component.pk).piece.pk, piece.pk)
        request = RequestFactory().get('/')
        request.user = get_user_model().objects.create_superuser('reviewer', 'a@example.com', 'pass')
        for model in (Product, DeskSet, Piece, PriceStock):
            queryset = admin.site._registry[model].get_queryset(request)
            self.assertNotIn(old.pk, queryset.values_list('pk', flat=True))
            self.assertNotIn(piece.pk, queryset.values_list('pk', flat=True))
        self.assertEqual(self.client.get('/api/products/retired-set/').status_code, 404)
        self.assertEqual(self.client.get('/api/products/retired-piece/').status_code, 404)
        self.assertEqual(self.client.get('/api/products/').json()['count'], 1)
        Collection.all_objects.filter(pk=collection.pk).update(is_archived=True)
        self.assertFalse(Collection.objects.exists())
        self.assertEqual(Product.objects.get(pk=current.pk).collection.pk, collection.pk)
