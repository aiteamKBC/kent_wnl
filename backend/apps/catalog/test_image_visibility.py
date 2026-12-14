from django.test import TestCase

from .models import Collection, Product, ProductImage, ProductType, SetComponent


class ImageVisibilityTests(TestCase):
    def test_hidden_images_are_absent_from_tiles_galleries_and_components(self):
        collection = Collection.objects.create(slug='clean', name='Clean')
        kind = ProductType.objects.create(slug='clean-piece', name='Piece')
        piece = Product.objects.create(slug='clean-piece', name='Piece', collection=collection, product_type=kind)
        full = Product.objects.create(slug='clean-set', name='Set', collection=collection, product_type=kind, is_full_set=True)
        SetComponent.objects.create(set=full, piece=piece)
        ProductImage.objects.create(product=piece, image_url='https://example.com/measurements.jpg', is_primary=True, is_visible=False)
        ProductImage.objects.create(product=piece, image_url='https://example.com/clean.jpg', order=1)
        for path in ['/api/products/', '/api/products/clean-piece/', '/api/products/clean-set/']:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertNotContains(response, 'measurements.jpg')
            self.assertContains(response, 'clean.jpg')
        self.assertEqual(piece.images.count(), 2)
