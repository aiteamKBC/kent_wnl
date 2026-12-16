from .test_api import CatalogFixture
from .models import ProductType


class CatalogFilterTests(CatalogFixture):
    def results(self, **params):
        response = self.client.get("/api/products/", {"lang": "en", **params})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_search_matches_collection_and_excludes_hidden_products(self):
        result = self.results(q="Filora")
        self.assertEqual({p["slug"] for p in result["results"]}, {self.pad.slug, self.box.slug})
        self.assertEqual(self.results(q="no matching piece")["count"], 0)

    def test_multiple_filters_intersect_and_do_not_duplicate_finishes(self):
        result = self.results(
            collection="filora,leyenda", finish="walnut-black,mahogany-black", type="desk-pads"
        )
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["results"][0]["slug"], self.pad.slug)
        self.assertEqual(self.results(finish="mahogany-black", collection="leyenda")["count"], 0)

    def test_personalization_and_ordering_work_with_pagination(self):
        self.pad.is_personalizable = True
        self.pad.product_type = ProductType.objects.create(slug="nameplates", name_en="Nameplates")
        self.pad.save()
        result = self.results(personalizable="1", page_size=9)
        self.assertEqual([p["slug"] for p in result["results"]], [self.pad.slug])
        result = self.results(sort="name", page_size=2)
        self.assertEqual(len(result["results"]), 2)
        self.assertIsNotNone(result["next"])
        names = [p["name"] for p in self.results(sort="name")["results"]]
        self.assertEqual(names, sorted(names))

    def test_pieces_only_excludes_sets_before_counting_and_pagination(self):
        result = self.results(pieces_only="1", page_size=1)
        self.assertEqual(result["count"], 2)
        self.assertFalse(result["results"][0]["is_full_set"])
        self.assertEqual(self.results(pieces_only="1", type="full-sets")["count"], 0)
        self.assertEqual(self.results(pieces_only="1", type="desk-pads")["count"], 1)
        self.assertEqual(self.results(type="full-sets")["count"], 2)

    def test_regular_piece_cannot_be_personalized_even_with_legacy_flag(self):
        self.pad.is_personalizable = True
        self.pad.save()
        self.assertEqual(self.results(personalizable="1")["count"], 0)
        result = self.results(type="desk-pads")
        self.assertFalse(result["results"][0]["is_personalizable"])
