from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(LOCAL_PREVIEW_ADMIN=False)
class BarcodeReportTests(TestCase):
    def test_report_requires_authorized_admin_and_is_read_only(self):
        url = reverse("admin-barcodes")
        self.assertEqual(self.client.get(url).status_code, 302)
        user = get_user_model().objects.create_user("barcode-staff", is_staff=True)
        self.client.force_login(user)
        self.assertEqual(self.client.get(url).status_code, 403)
        user.is_superuser = True
        user.save()
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '<iframe')
        self.assertContains(response, 'name="q"')
        self.assertContains(response, url)
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_live_rows_search_and_categories_do_not_modify_codes(self):
        from .models import Collection, ProductType, Product, CrystalProduct
        collection = Collection.objects.create(name_ar="مجموعة", slug="barcode-group")
        kind = ProductType.objects.create(name_ar="نوع", slug="barcode-type")
        piece = Product.objects.create(name_ar="قطعة اختبار", slug="barcode-piece", collection=collection, product_type=kind, code="EXISTING")
        Product.objects.create(name_ar="طقم اختبار", slug="barcode-set", collection=collection, product_type=kind, is_full_set=True)
        CrystalProduct.objects.create(name_ar="كريستال اختبار", slug="barcode-crystal", color="gold")
        user = get_user_model().objects.create_superuser("barcode-admin", password="test-only")
        self.client.force_login(user)
        url = reverse("admin-barcodes")
        response = self.client.get(url)
        self.assertEqual(response.context['total'], 3)
        self.assertContains(response, 'KFT-PCS-')
        self.assertContains(response, 'KFT-SET-')
        self.assertContains(response, 'KFT-CRY-')
        response = self.client.get(url, {'kind': 'pieces', 'q': 'EXISTING', 'state': 'missing'})
        self.assertEqual(response.context['page'].paginator.count, 1)
        self.assertContains(response, 'EXISTING')
        self.assertNotContains(response, 'KFT-SET-')
        piece.refresh_from_db()
        self.assertEqual(piece.code, 'EXISTING')
        self.assertContains(self.client.get(url, {'q': 'no-match'}), 'لا توجد أصناف مطابقة')
