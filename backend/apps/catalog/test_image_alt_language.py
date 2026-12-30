from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase
from django.utils.translation import override

from .serializers import product_image_payload


class ImageAltLanguageTests(SimpleTestCase):
    def test_english_uses_product_name_for_arabic_alt(self):
        image = SimpleNamespace(alt="صورة الطقم", image_url="/set.jpg", pk=1, finish_id=None, is_primary=True, is_visible=True)
        product = SimpleNamespace(name="Desk set", name_en="Desk set")
        with patch("apps.catalog.serializers.image_payload", return_value=None), override("en"):
            self.assertEqual(product_image_payload(image, product)["alt"], "Desk set")
        with patch("apps.catalog.serializers.image_payload", return_value=None), override("ar"):
            self.assertEqual(product_image_payload(image, product)["alt"], "صورة الطقم")
