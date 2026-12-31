import json
import re
import tempfile
from email.message import Message
from html import unescape
from pathlib import Path
from xml.etree import ElementTree

from django.test import TestCase, override_settings

from apps.catalog.models import Collection, Product, ProductImage, ProductType
from scripts.check_public_seo import check

from .models import SiteSettings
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
            track_stock=True,
            stock_quantity=0,
            seo_title_ar="عنوان مخصص",
            short_description_en="A leather desk pad.",
        )

    def test_localized_titles_and_reciprocal_alternates(self):
        ar = metadata("/ar/products/desk-pad")
        en = metadata("/en/products/desk-pad")
        self.assertIn("عنوان مخصص", ar["title"])
        self.assertIn("Desk pad", en["title"])
        self.assertEqual(ar["alternates"], en["alternates"])
        self.assertEqual(en["canonical"], "https://kent.example/en/products/desk-pad")

    def test_sitemap_and_html_language_pairs(self):
        root = ElementTree.fromstring(self.client.get("/sitemap.xml").content)  # noqa: S314
        origin = "https://kent.example"
        entries = {node.findtext("{*}loc"): node for node in root}
        self.assertEqual(len(entries), len(root))
        self.assertIn(origin + "/ar/collections/wood", entries)
        with tempfile.TemporaryDirectory() as directory, override_settings(FRONTEND_DIST=Path(directory)):
            Path(directory, "index.html").write_text("<html><head></head></html>")
            for url, entry in entries.items():
                with self.subTest(url=url):
                    path = url.removeprefix(origin)
                    expected = {lang: origin + "/" + lang + path[3:] for lang in ("ar", "en")}
                    expected["x-default"] = expected["ar"]
                    links = entry.findall("{http://www.w3.org/1999/xhtml}link")
                    self.assertEqual(len(links), 3)
                    self.assertEqual({a.get("hreflang"): a.get("href") for a in links}, expected)
                    response = self.client.get(path + "?utm_source=test")
                    self.assertEqual(response.status_code, 200)
                    html = response.content.decode()
                    self.assertIn(f'rel="canonical" href="{url}"', html)
                    self.assertEqual(html.count('rel="alternate"'), 3)
                    for lang, href in expected.items():
                        self.assertIn(href, entries)
                        self.assertIn(f'hreflang="{lang}" href="{href}"', html)
                    robots = response["X-Robots-Tag"]
                    self.assertTrue(robots.startswith("index,"))
                    self.assertIn(f'name="robots" content="{robots}"', html)

    def test_private_and_filtered_html_omit_language_links(self):
        with tempfile.TemporaryDirectory() as directory, override_settings(FRONTEND_DIST=Path(directory)):
            Path(directory, "index.html").write_text("<html><head></head></html>")
            for lang in ("ar", "en"):
                for route in ("cart", "orders", "checkout", "checkout/result?ref=test&token=demo",
                              "products?type=pads", "sets?q=test", "products/desk-pad?finish=wood"):
                    path = f"/{lang}/{route}"
                    with self.subTest(path=path):
                        response = self.client.get(path)
                        self.assertEqual(response.status_code, 200)
                        self.assertEqual(response["X-Robots-Tag"], "noindex,follow")
                        self.assertContains(response, 'name="robots" content="noindex,follow"')
                        self.assertNotContains(response, "hreflang=")
                        self.assertContains(response, f'rel="canonical" href="https://kent.example{path.split("?")[0]}"')

    def test_product_copy_preserves_dashboard_and_localized_breadcrumbs(self):
        self.product.is_full_set = True
        self.product.piece_count = 11
        self.product.is_personalizable = True
        self.product.seo_description_ar = "وصف مخصص للعميل"
        self.product.short_description_en = "Natural walnut and leather. " * 10
        self.product.save()
        ar = metadata("/ar/products/desk-pad")
        en = metadata("/en/products/desk-pad")
        self.assertEqual(ar["description"], self.product.seo_description_ar)
        self.assertNotIn("11", ar["title"])
        self.assertIn("11 pieces", en["title"])
        self.assertLessEqual(len(en["description"]), 170)
        self.assertTrue(en["description"].endswith("…"))
        self.assertGreater(len(en["schema"][0]["description"]), 170)
        for lang, data in (("ar", ar), ("en", en)):
            crumbs = data["schema"][-1]["itemListElement"]
            self.assertEqual([c["position"] for c in crumbs], [1, 2, 3])
            self.assertEqual(crumbs[1]["item"], f"https://kent.example/{lang}/collections/wood")
            self.assertEqual(crumbs[1]["name"], getattr(self.collection, f"name_{lang}"))
            self.assertEqual(crumbs[2]["name"], getattr(self.product, f"name_{lang}"))
            self.assertEqual(crumbs[2]["item"], data["canonical"])

    def test_missing_description_uses_real_collection(self):
        self.product.short_description_en = ""
        self.product.description_en = ""
        self.product.save()
        data = metadata("/en/products/desk-pad")
        self.assertIn("Wood", data["description"])
        self.assertIn("Desk pad", data["description"])

    def test_public_check_detects_spa_fallback(self):
        def get(url):
            response = self.client.get(url.removeprefix("https://kent.example"))
            headers = Message()
            for name, value in response.items():
                headers[name] = value
            return response.status_code, headers, response.content.decode()

        with tempfile.TemporaryDirectory() as directory, override_settings(FRONTEND_DIST=Path(directory)):
            Path(directory, "index.html").write_text("<html><head></head><body></body></html>")
            self.assertEqual(check("https://kent.example", "desk-pad", get), [])
            fallback = get("https://kent.example/ar")
            errors = check("https://kent.example", "desk-pad", lambda url: fallback)
            for path in ("/robots.txt", "/sitemap.xml", "/en/products/kent-seo-missing-70481932"):
                self.assertTrue(any(e.startswith(path + ":") for e in errors))

    def test_external_product_photo_does_not_break_metadata(self):
        ProductImage.objects.create(product=self.product, is_primary=True, image_url='https://example.com/plate.png')
        response = self.client.get('/api/seo/', {'path': '/ar/products/desk-pad'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('https://example.com/plate.png', response.content.decode())
        product = self.client.get('/api/products/desk-pad/').json()
        self.assertEqual(product['images'][0]['renditions'], {})
        self.assertEqual(product['images'][0]['src'], 'https://example.com/plate.png')
        self.assertEqual(product['image']['original'], 'https://example.com/plate.png')

    def test_product_image_respects_visibility_and_excludes_site_fallback(self):
        site = SiteSettings.get_solo()
        site.default_og_image = "social/default.jpg"
        site.save()
        ProductImage.objects.create(
            product=self.product, is_primary=True, is_visible=False,
            image_url="https://example.com/hidden.jpg",
        )
        data = metadata("/en/products/desk-pad")
        self.assertTrue(data["image"].endswith("social/default.jpg"))
        self.assertNotIn("image", data["schema"][0])
        ProductImage.objects.create(product=self.product, image_url="https://example.com/public.jpg")
        for lang in ("ar", "en"):
            data = metadata(f"/{lang}/products/desk-pad")
            self.assertEqual(data["schema"][0]["image"], ["https://example.com/public.jpg"])
            self.assertNotIn("hidden.jpg", json.dumps(data))

    def test_product_offer_matches_catalog(self):
        self.product.stock_quantity = 2
        self.product.save()
        for lang in ("ar", "en"):
            public = self.client.get("/api/products/desk-pad/", {"lang": lang}).json()
            data = metadata(f"/{lang}/products/desk-pad")
            item = data["schema"][0]
            self.assertEqual(item["name"], public["name"])
            self.assertEqual(item["url"], data["canonical"])
            self.assertEqual(item["offers"]["url"], data["canonical"])
            self.assertEqual(item["offers"]["availability"], "https://schema.org/InStock")
            self.assertEqual(item["offers"]["priceCurrency"], public["currency"])
            self.assertEqual(float(item["offers"]["price"]), float(public["price"]))
        for show_price in (True, False):
            self.product.show_price = show_price
            self.product.is_purchasable = False
            self.product.save()
            self.assertNotIn("offers", metadata("/ar/products/desk-pad")["schema"][0])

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

    def test_actual_price_stock_and_no_invented_ratings(self):
        item = metadata("/en/products/desk-pad")["schema"][0]
        self.assertEqual(item["offers"]["price"], "500.00")
        self.assertEqual(item["offers"]["availability"], "https://schema.org/OutOfStock")
        self.assertNotIn("aggregateRating", item)
        self.product.is_purchasable = False
        self.product.show_price = False
        self.product.save()
        self.assertNotIn("offers", metadata("/en/products/desk-pad")["schema"][0])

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
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"].split(";")[0], "application/xml")
        root = ElementTree.fromstring(response.content)  # noqa: S314 - our own generated XML
        self.assertEqual(root.tag, "{http://www.sitemaps.org/schemas/sitemap/0.9}urlset")
        urls = [node.text for node in root.findall("{*}url/{*}loc")]
        for url in urls:
            self.assertRegex(url, r"^https://kent[.]example/(ar|en)(/|$)")
            self.assertNotRegex(url, r"/(cart|admin|checkout|orders|my-orders)(/|$)")
        self.product.is_active = False
        self.product.save()
        self.assertNotIn(b"desk-pad", self.client.get("/sitemap.xml").content)
        self.product.is_active = True
        self.product.save()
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
        response = self.client.get("/robots.txt")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"].split(";")[0], "text/plain")
        lines = response.content.splitlines()
        self.assertIn(b"Sitemap: https://kent.example/sitemap.xml", lines)
        self.assertNotIn(b"Disallow: /", lines)

    def test_proxy_rule_scope(self):
        rules = Path(__file__).resolve().parents[2] / "scripts" / "kent-seo.rules"
        directive, pattern, target, flags = rules.read_text().split()
        self.assertEqual((directive, target, flags), ("RewriteRule", "http://kent-wnl/$1", "[P,L]"))
        for name in ("robots.txt", "sitemap.xml"):
            for prefix in ("", "/"):
                self.assertEqual(re.match(pattern, prefix + name).group(1), name)
        for path in ("/api/orders/", "/ar/checkout", "/admin/", "/static/a.js",
                     "/media/public/a", "/robotsXtxt", "/sitemap.xml.bak", "/ar/robots.txt"):
            self.assertIsNone(re.match(pattern, path))

    def test_storefront_rule_scope(self):
        rules = Path(__file__).resolve().parents[2] / "scripts" / "kent-storefront.rules"
        _, pattern, target, flags = rules.read_text().split()
        self.assertEqual((target, flags), ("http://kent-wnl/$1", "[P,L]"))
        for path in ("ar", "en/", "ar/products/desk-pad", "en/products/missing/"):
            for prefix in ("", "/"):
                self.assertEqual(re.match(pattern, prefix + path).group(1), path)
        for path in ("/ar/checkout", "/en/crystal/a", "/ar/showroom", "/api/orders/",
                     "/admin/", "/assets/app.js", "/ar/products/test.js", "/en/cart"):
            self.assertIsNone(re.match(pattern, path))

    def test_initial_head_matches_navigation_metadata(self):
        with tempfile.TemporaryDirectory() as directory, override_settings(FRONTEND_DIST=Path(directory)):
            Path(directory, "index.html").write_text(
                '<html lang="ar"><head><title>old</title></head><body></body></html>'
            )
            for path in ("/ar", "/en", "/ar/products/desk-pad", "/en/products/desk-pad",
                         "/ar/products/desk-pad?finish=wood", "/en/products/missing"):
                with self.subTest(path=path):
                    data = self.client.get("/api/seo/", {"path": path}).json()
                    response = self.client.get(path)
                    self.assertEqual(response.status_code, 404 if path.endswith("missing") else 200)
                    self.assertEqual(response["X-Robots-Tag"], data["robots"])
                    html = response.content.decode()
                    lang = data["lang"]
                    direction = "rtl" if lang == "ar" else "ltr"
                    self.assertIn(f'lang="{lang}" dir="{direction}"', html)
                    for marker, expected in (
                        ("<title>", data["title"]),
                        ('name="description" content="', data["description"]),
                        ('property="og:title" content="', data["title"]),
                        ('name="twitter:title" content="', data["title"]),
                        ('rel="canonical" href="', data["canonical"]),
                        ('property="og:site_name" content="', "كنت فاين تاتش" if lang == "ar" else "Kent Fine Touch"),
                    ):
                        self.assertEqual(html.count(marker), 1)
                        value = html.split(marker)[1].split("<" if marker == "<title>" else '"')[0]
                        self.assertEqual(unescape(value), expected)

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
