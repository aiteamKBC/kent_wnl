from django.test import TestCase

from .models import Collection, Finish, Product, ProductType, SetComponent


class ColorFamilyTests(TestCase):
    def test_configurations_share_one_card_without_losing_stock_records(self):
        kind = ProductType.objects.get(slug='full-sets')
        for slug in ('leyenda-brown-oval', 'leyenda-brown-nameplate',
                     'leyenda-brown-crystal', 'lilac', 'lilac-clock',
                     'cardian-bino', 'quadrad'):
            collection = Collection.objects.create(slug=slug, name_en=slug)
            Product.objects.create(slug=slug+'-set', name_en=slug,
                                   collection=collection, product_type=kind, is_full_set=True)
        page = self.listing(type='full-sets', group_colors='1', page_size=48)
        self.assertEqual(page['count'], 4)  # Trust, Cardian, Leyenda, Lilac
        self.assertEqual(self.listing(type='full-sets')['count'], 13)
        filtered = self.listing(type='full-sets', group_colors='1', collection='leyenda-brown-crystal')
        self.assertEqual([p['slug'] for p in filtered['results']], ['leyenda-brown-crystal-set'])

    @classmethod
    def setUpTestData(cls):
        sets = ProductType.objects.create(slug="full-sets", name_en="Sets")
        pads = ProductType.objects.create(slug="desk-pads", name_en="Pads")
        for index, slug in enumerate(
            ("trust", "silver", "trust-black", "trust-brown", "doba", "green")
        ):
            collection = Collection.objects.create(slug=slug, name_en=slug, order=index)
            finish = Finish.objects.create(slug=slug, name_en=slug, swatch_hex="#123456")
            for suffix, kind, full in (("set", sets, True), ("desk-pad", pads, False)):
                product = Product.objects.create(
                    slug=f"{slug}-{suffix}",
                    name_en=f"{slug} {suffix}",
                    collection=collection,
                    product_type=kind,
                    is_full_set=full,
                    default_finish=finish,
                    price_egp=100 + index,
                    show_price=True,
                )
                product.finishes.add(finish)

    def listing(self, **params):
        response = self.client.get("/api/products/", params)
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_grouping_precedes_pagination_and_preserves_individual_sets(self):
        page = self.listing(type="full-sets", group_colors="1", page_size=1)
        self.assertEqual(page["count"], 2)
        self.assertIsNotNone(page["next"])
        self.assertEqual(self.listing(type="full-sets")["count"], 6)
        self.assertEqual(self.listing(pieces_only="1")["count"], 6)

    def test_filtered_colour_remains_available(self):
        page = self.listing(type="full-sets", group_colors="1", collection="trust-brown")
        self.assertEqual([item["slug"] for item in page["results"]], ["trust-brown-set"])

    def test_piece_colour_duplicates_are_grouped_before_pagination(self):
        page = self.listing(pieces_only='1', group_colors='1', page_size=1)
        self.assertEqual(page['count'], 2)
        self.assertEqual(len(page['results'][0]['color_variants']), 4)
        filtered = self.listing(pieces_only='1', group_colors='1', collection='trust-brown')
        self.assertEqual(filtered['results'][0]['slug'], 'trust-brown-desk-pad')
        self.assertEqual(self.listing(pieces_only='1')['count'], 6)

    def test_admin_family_overrides_legacy_collection_group(self):
        Collection.objects.filter(slug='trust-black').update(color_family='trust-special-edition')
        page = self.listing(type='full-sets', group_colors='1')
        self.assertEqual(page['count'], 3)
        self.assertIn('trust-black-set', [item['slug'] for item in page['results']])

    def test_configuration_choices_survive_inline_color_loading(self):
        base = Product.objects.get(slug='trust-set')
        variant = Product.objects.get(slug='trust-black-set')
        base.related_products.add(variant)
        response = self.client.get('/api/products/trust-set/', {'inline_color': '1'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item['slug'] for item in response.json()['related']], [variant.slug])

    def test_new_database_color_is_available_on_piece_cards(self):
        Collection.objects.filter(slug__in=['doba','green']).update(color_family='doba')
        collection=Collection.objects.create(slug='silver-v2',name_en='Silver',color_family='doba')
        base=Product.objects.get(slug='doba-desk-pad')
        extra=Product.objects.create(slug='silver-v2-desk-pad',name_en='Silver pad',
                                     collection=collection,product_type=base.product_type)
        extra.finishes.add(Finish.objects.get(slug='silver'))
        data=self.client.get('/api/products/doba-desk-pad/').json()
        self.assertEqual({v['slug'] for v in data['color_variants']},
                         {'doba-desk-pad','green-desk-pad','silver-v2-desk-pad'})

    def test_piece_cards_offer_the_same_colors_as_piece_details(self):
        cards = self.listing(pieces_only='1')['results']
        card = next(item for item in cards if item['slug'] == 'trust-desk-pad')
        detail = self.client.get('/api/products/trust-desk-pad/').json()
        self.assertEqual(card['color_variants'], detail['color_variants'])
        self.assertEqual(len(card['color_variants']), 4)

    def test_grouping_does_not_load_galleries_before_pagination(self):
        from .color_families import grouped_sets
        from .views import product_queryset

        with self.assertNumQueries(1):
            grouped = grouped_sets(product_queryset().filter(is_full_set=True))
        self.assertEqual(grouped.count(), 2)

    def test_piece_links_match_component_and_keep_independent_prices(self):
        for slug, count in (("trust", 4), ("doba", 2)):
            response = self.client.get(f"/api/products/{slug}-desk-pad/")
            self.assertEqual(response.status_code, 200)
            variants = response.json()["color_variants"]
            self.assertEqual(len(variants), count)
            self.assertTrue(all(item["slug"].endswith("-desk-pad") for item in variants))
        self.assertEqual(Product.objects.get(slug="trust-brown-desk-pad").price_egp, 103)
        Product.objects.filter(slug="silver-desk-pad").update(is_active=False)
        variants = self.client.get("/api/products/trust-desk-pad/").json()["color_variants"]
        self.assertEqual(len(variants), 3)

    def test_crystal_is_excluded_before_piece_pagination(self):
        pad = Product.objects.get(slug="trust-desk-pad")
        Product.objects.create(
            slug="trust-crystal-stand",
            name_en="Crystal stand",
            collection=pad.collection,
            product_type=pad.product_type,
        )
        self.assertEqual(self.listing(pieces_only="1", page_size=1)["count"], 6)
        self.assertEqual(self.client.get("/api/products/trust-crystal-stand/").status_code, 200)

    def test_set_components_share_standalone_colors_and_variant_prices(self):
        for collection in ('trust', 'doba'):
            parent = Product.objects.get(slug=f'{collection}-set')
            piece = Product.objects.get(slug=f'{collection}-desk-pad')
            SetComponent.objects.create(set=parent, piece=piece, finish=piece.default_finish, quantity=1)
            response = self.client.get(f'/api/products/{parent.slug}/').json()
            colors = response['components'][0]['color_variants']
            self.assertEqual(colors, self.client.get(f'/api/products/{piece.slug}/').json()['color_variants'])
            for color in colors:
                variant = self.client.get(f"/api/products/{color['slug']}/").json()
                self.assertEqual(variant['slug'], color['slug'])
                self.assertEqual(variant['price'], float(Product.objects.get(slug=color['slug']).price_egp))
                self.assertIn(color['finish']['slug'], [f['slug'] for f in variant['finishes']])

    def test_hidden_collections_are_not_offered_as_piece_colors(self):
        Collection.objects.filter(slug='silver').update(is_active=False)
        colors = self.client.get('/api/products/trust-desk-pad/').json()['color_variants']
        self.assertNotIn('silver-desk-pad', [item['slug'] for item in colors])

    def test_inline_color_keeps_product_and_purchase_data_without_related_queries(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as full_queries:
            full = self.client.get('/api/products/trust-desk-pad/').json()
        with CaptureQueriesContext(connection) as inline_queries:
            inline = self.client.get('/api/products/trust-desk-pad/?inline_color=1').json()
        for key in ('slug', 'price', 'finishes', 'color_variants', 'images', 'images_by_finish', 'in_stock', 'is_purchasable'):
            self.assertEqual(inline[key], full[key])
        self.assertEqual(inline['related'], [])
        self.assertLess(len(inline_queries), len(full_queries))
