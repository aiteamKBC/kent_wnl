import json
import tempfile
from pathlib import Path
from xml.etree import ElementTree

from django.test import TestCase, override_settings

from apps.catalog.models import Collection, Product, ProductImage, ProductType

from .seo import metadata


@override_settings(SITE_URL="https://kent.example", SEO_INDEXABLE=True)
class SeoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.collection = Collection.objects.create(slug="wood", name_ar="خشب", name_en="Wood")
        kind = ProductType.objects.create(slug="pads", name="Pads")
        cls.product = Product.objects.create(
            slug="desk-pad",
            name_ar="قاعدة مكتب",
            name_en="Desk pad",
            collection=cls.collection,
            product_type=kind,
            price_egp="500.00",
            show_price=True,
            is_purchasable=True,
            sold_individually=True,
            track_stock=True,
            stock_quantity=0,
            seo_title_ar="عنوان مخصص",
            short_description_en="A leather desk pad.",
        )

    def test_wnl_box_correction(self):
        from django.core.management import call_command
        from django.core.management.base import CommandError
        from apps.catalog.management.commands.wnl_boxes import BOXES, OLD, plan

        for slug in BOXES:
            box = Product.objects.create(slug=slug, name_ar=OLD[0], name_en=OLD[1],
                                         collection=self.collection, product_type=self.product.product_type)
            ProductImage.objects.create(product=box, alt_en=OLD[1], alt_ar="وصف خاص")
        with tempfile.TemporaryDirectory() as folder:
            backup = Path(folder) / "boxes.json"
            call_command("wnl_boxes")
            self.assertEqual(len(plan()), 8)
            call_command("wnl_boxes", apply=backup)
            self.assertEqual(plan(), [])
            box.refresh_from_db()
            self.assertEqual(box.name_en, BOXES[box.slug][1])
            self.assertEqual(box.images.get().alt_ar, "وصف خاص")
            self.assertEqual(box.images.get().alt_en, box.name_en)
            self.assertIn(box.name_en, metadata("/en/products/" + box.slug)["title"])
            Product.objects.filter(pk=box.pk).update(name_en="Manual change")
            with self.assertRaises(CommandError):
                call_command("wnl_boxes", restore=backup)
            self.assertEqual(Product.objects.filter(name_en=OLD[1]).count(), 0)
            Product.objects.filter(pk=box.pk).update(name_en=BOXES[box.slug][1])
            call_command("wnl_boxes", restore=backup)
            self.assertEqual(len(plan()), 8)

    def test_localized_titles_and_reciprocal_alternates(self):
        ar = metadata("/ar/products/desk-pad")
        en = metadata("/en/products/desk-pad")
        self.assertIn("عنوان مخصص", ar["title"])
        self.assertIn("Desk pad", en["title"])
        self.assertEqual(ar["alternates"], en["alternates"])
        self.assertEqual(en["canonical"], "https://kent.example/en/products/desk-pad")

    def test_restock_does_not_change_copy_or_indexability(self):
        self.product.is_purchasable = False
        self.product.save()
        before = metadata("/en/products/desk-pad")
        self.product.stock_quantity = 7
        self.product.is_purchasable = True
        self.product.save()
        after = metadata("/en/products/desk-pad")
        for key in ("title", "description", "robots", "canonical"):
            self.assertEqual(before[key], after[key])
        self.assertTrue(before["robots"].startswith("index,"))
        self.assertNotIn("offers", before["schema"][0])

    def test_manual_description_beats_personalization(self):
        self.product.is_full_set = self.product.is_personalizable = True
        self.product.piece_count = 11
        self.product.seo_description_ar = "وصف مخصص"
        self.product.save()
        self.assertEqual(metadata("/ar/products/desk-pad")["description"], "وصف مخصص")
        self.assertIn("11-piece", metadata("/en/products/desk-pad")["title"])

    def test_shared_materials_have_collection_specific_descriptions(self):
        for slug in ("oak", "pine"):
            Collection.objects.create(slug=slug, name_en=slug.title(), name_ar=slug,
                                      descriptor_en="Wood and leather", descriptor_ar="خشب وجلد")
        for lang in ("ar", "en"):
            descriptions = [metadata(f"/{lang}/collections/{slug}")["description"] for slug in ("oak", "pine")]
            self.assertNotEqual(*descriptions)
            self.assertTrue(all(("خشب" if lang == "ar" else "Wood") in d for d in descriptions))

    def test_collection_overrides_remain_independent(self):
        self.collection.seo_title_en = "Custom Wood"
        self.collection.seo_description_ar = "مجموعة خاصة"
        self.collection.save()
        self.assertIn("Custom Wood", metadata("/en/collections/wood")["title"])
        self.assertEqual(metadata("/ar/collections/wood")["description"], "مجموعة خاصة")

    def test_external_product_photo_does_not_break_metadata(self):
        ProductImage.objects.create(product=self.product, is_primary=True, image_url='https://example.com/plate.png')
        response = self.client.get('/api/seo/', {'path': '/ar/products/desk-pad'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('https://example.com/plate.png', response.content.decode())
        product = self.client.get('/api/products/desk-pad/').json()
        self.assertEqual(product['images'][0]['renditions'], {})
        self.assertEqual(product['images'][0]['src'], 'https://example.com/plate.png')
        self.assertEqual(product['image']['original'], 'https://example.com/plate.png')

    def test_leyenda_nameplates_have_distinct_metadata_and_keep_overrides(self):
        for slug, ar, en in (
            ("leyenda-brown-oval-nameplate", "بيضاوية", "oval"),
            ("leyenda-brown-nameplate", "مستطيلة", "rectangular"),
        ):
            plate = Product.objects.create(
                slug=slug, collection=self.collection, product_type=self.product.product_type,
                name_ar="حامل لوحة الاسم", name_en="Nameplate holder",
            )
            for lang, shape in (("ar", ar), ("en", en)):
                path = f"/{lang}/products/{slug}"
                data = metadata(path)
                self.assertIn(shape, data["title"])
                self.assertIn(shape, data["description"])
                self.assertIn(shape, data["schema"][0]["description"])
                self.assertEqual(data["canonical"], "https://kent.example" + path)
            plate.seo_title_en = "Custom plate"
            plate.seo_description_en = "Custom description"
            plate.save()
            data = metadata(f"/en/products/{slug}")
            self.assertIn("Custom plate", data["title"])
            self.assertEqual(data["description"], "Custom description")

    def test_nameplate_metadata_includes_all_engraving_colors(self):
        plate_type = ProductType.objects.create(slug="nameplates", name="Nameplates")
        self.product.product_type = plate_type
        self.product.is_personalizable = True
        self.product.save()
        result = metadata("/en/products/desk-pad")
        for color in ("gold", "silver", "black"):
            self.assertIn(color, result["description"])
            self.assertIn(color, result["schema"][0]["description"])

    def test_filters_noindex_but_tracking_preserves_indexability(self):
        result = metadata("/en/products?finish=black&utm_source=test")
        self.assertEqual(result["canonical"], "https://kent.example/en/products")
        self.assertEqual(result["robots"], "noindex,follow")
        self.assertTrue(metadata("/en/products?utm_source=test")["robots"].startswith("index"))

    def test_private_and_placeholder_routes_not_indexed(self):
        for route in ("cart", "checkout", "checkout/result", "legal/privacy"):
            with self.subTest(route=route):
                result = metadata("/ar/" + route)
                self.assertEqual(result["robots"], "noindex,follow")
                self.assertFalse(result["alternates"])

    def test_public_product_reviews(self):
        from apps.reviews.models import Review

        def item(lang="en", enabled="1"):
            return self.client.get("/api/seo/", {
                "path": f"/{lang}/products/desk-pad", "reviews": enabled,
            }).json()["schema"][0]

        def add(**changes):
            return Review.objects.create(**{
                "product": self.product, "author_name": "Sam", "rating": 4,
                "comment": "Good", "is_published": True, "consent_display": True,
                "author_email": "private@example.com", **changes,
            })

        add(is_published=False)
        add(consent_display=False)
        add(product=None)
        add(kind="SITE")
        self.assertNotIn("aggregateRating", item())
        stars = add(comment=" ", rating=3)
        self.assertNotIn("review", item())
        review = add()
        self.assertNotIn("aggregateRating", item(enabled="0"))
        for lang in ("ar", "en"):
            data = item(lang)
            self.assertEqual(data["aggregateRating"]["ratingCount"], 2)
            self.assertEqual(data["aggregateRating"]["ratingValue"], 3.5)
            self.assertEqual([r["reviewBody"] for r in data["review"]], ["Good"])
            self.assertNotIn("private@example.com", str(data))
        review.is_published = False
        review.save()
        self.assertNotIn("review", item())
        stars.consent_display = False
        stars.save()
        self.assertNotIn("aggregateRating", item())

    def test_offer_terms(self):
        from apps.orders.models import ShippingZone
        from apps.orders.protection import current_policy

        ShippingZone.objects.all().update(is_active=False)
        zone = ShippingZone.objects.create(governorate="Test", fee_egp=180)
        ShippingZone.objects.create(governorate="Other", fee_egp=120)
        ShippingZone.objects.create(governorate="Disabled", fee_egp=250, is_active=False)
        def offer(lang):
            return metadata(f"/{lang}/products/desk-pad")["schema"][0]["offers"]

        self.assertNotIn("shippingDetails", offer("en"))
        self.product.stock_quantity = 1
        self.product.save()
        for lang in ("ar", "en"):
            data = offer(lang)
            shipping = data["shippingDetails"]
            self.assertEqual(shipping["shippingRate"]["maxValue"], "180.00")
            for key, days in (("handlingTime", 1), ("transitTime", 3)):
                self.assertEqual(shipping["deliveryTime"][key], {
                    "@type": "QuantitativeValue", "minValue": days, "maxValue": days, "unitCode": "DAY",
                })
            self.assertEqual(data["hasMerchantReturnPolicy"]["merchantReturnDays"], current_policy()["days"])
        zone.is_active = False
        zone.save()
        self.product.is_personalizable = True
        self.product.is_full_set = True
        self.product.save()
        for lang in ("ar", "en"):
            policy = offer(lang)["hasMerchantReturnPolicy"]
            self.assertEqual(policy["description"], current_policy()["body_" + lang])
            self.assertEqual(policy["applicableCountry"], "EG")
            self.assertEqual(policy["returnFees"], "https://schema.org/FreeReturn")
            self.assertNotIn("returnShippingFeesAmount", policy)
            self.assertNotIn("ReturnInStore", str(policy.get("returnMethod", "")))
        self.assertEqual(offer("ar")["shippingDetails"]["shippingRate"]["maxValue"], "120.00")
        ShippingZone.objects.all().update(is_active=False)
        self.product.is_personalizable = False
        self.product.track_stock = False
        self.product.save()
        self.assertNotIn("shippingDetails", offer("en"))
        self.assertEqual(offer("en")["hasMerchantReturnPolicy"]["merchantReturnDays"], current_policy()["days"])

    def test_actual_price_stock_and_no_invented_ratings(self):
        item = metadata("/en/products/desk-pad")["schema"][0]
        self.assertEqual(item["offers"]["price"], "500.00")
        self.assertEqual(item["offers"]["availability"], "https://schema.org/OutOfStock")
        self.assertNotIn("aggregateRating", item)
        self.product.stock_quantity = 2
        self.product.save()
        offer = metadata("/ar/products/desk-pad")["schema"][0]["offers"]
        self.assertEqual(offer["availability"], "https://schema.org/InStock")
        self.assertEqual(offer["priceCurrency"], "EGP")
        self.product.sold_individually = False
        self.product.save()
        self.assertNotIn("offers", metadata("/en/products/desk-pad")["schema"][0])
        self.product.is_full_set = True
        self.product.save()
        self.assertIn("offers", metadata("/en/products/desk-pad")["schema"][0])
        self.product.is_purchasable = False
        self.product.show_price = False
        self.product.save()
        self.assertNotIn("offers", metadata("/en/products/desk-pad")["schema"][0])

    def test_product_gallery_uses_unique_public_images_primary_first(self):
        for filename, primary, visible in [
            ("hidden", True, False), ("side", False, True),
            ("front", True, True), ("side", False, True),
        ]:
            ProductImage.objects.create(
                product=self.product, image_url=f"https://example.com/{filename}.jpg",
                is_primary=primary, is_visible=visible,
            )
        data = metadata("/en/products/desk-pad")
        self.assertEqual(data["image"], "https://example.com/front.jpg")
        self.assertEqual(data["schema"][0]["image"], [
            "https://example.com/front.jpg", "https://example.com/side.jpg",
        ])

    def test_hidden_images_are_not_published(self):
        ProductImage.objects.create(product=self.product, image_url="https://example.com/x.jpg", is_visible=False)
        self.assertNotIn("image", metadata("/ar/products/desk-pad")["schema"][0])

    def test_inactive_product_and_collection_return_missing(self):
        self.product.is_active = False
        self.product.save()
        self.assertEqual(metadata("/ar/products/desk-pad")["status"], 404)
        self.product.is_active = True
        self.product.save()
        self.collection.is_active = False
        self.collection.save()
        self.assertEqual(metadata("/ar/products/desk-pad")["status"], 404)
        self.assertEqual(metadata("/ar/collections/wood")["status"], 404)

    def test_sitemap_contains_only_public_active_routes(self):
        response = self.client.get("/sitemap.xml")
        root = ElementTree.fromstring(response.content)  # noqa: S314 - our own generated XML
        urls = [node.text for node in root.findall("{*}url/{*}loc")]
        self.assertIn("https://kent.example/ar/products/desk-pad", urls)
        self.assertIn("https://kent.example/en/products/desk-pad", urls)
        self.assertFalse(any("checkout" in url or "legal/" in url for url in urls))
        self.collection.is_active = False
        self.collection.save()
        self.assertNotIn(b"desk-pad", self.client.get("/sitemap.xml").content)

    @override_settings(SEO_INDEXABLE=False)
    def test_preview_is_not_indexable(self):
        self.assertEqual(self.client.get("/robots.txt").content, b"User-agent: *\nDisallow: /\n")
        self.assertEqual(metadata("/ar")["robots"], "noindex,follow")

    def test_public_robots_advertises_sitemap(self):
        rules = self.client.get("/robots.txt").content.splitlines()
        self.assertIn(b"Allow: /api/products/", rules)
        self.assertIn(b"Allow: /api/seo/", rules)
        self.assertIn(b"Disallow: /api/", rules)
        self.assertNotIn(b"Allow: /api/orders/", rules)
        self.assertIn(
            b"Sitemap: https://kent.example/sitemap.xml", self.client.get("/robots.txt").content
        )

    def test_api_rejects_external_paths(self):
        self.assertEqual(
            self.client.get("/api/seo/", {"path": "https://evil.example"}).status_code, 400
        )

    def test_initial_html_metadata_escaping_and_real_404(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "index.html").write_text(
                '<html lang="ar"><head><title>old</title></head><body><div id="root"></div></body></html>'
            )
            with override_settings(FRONTEND_DIST=Path(directory)):
                self.product.name_en = '</script><script>alert("x")</script>'
                self.product.save()
                response = self.client.get("/en/products/desk-pad")
                html = response.content.decode()
                self.assertEqual(response.status_code, 200)
                self.assertEqual(html.count("<title>"), 1)
                self.assertIn('rel="canonical"', html)
                self.assertNotIn('<script>alert("x")', html)
                raw = html.split('type="application/ld+json">')[1].split("</script>")[0]
                self.assertTrue(json.loads(raw))
                self.assertEqual(self.client.get("/en/products/missing").status_code, 404)
                self.assertEqual(self.client.get("/en/missing").status_code, 404)
