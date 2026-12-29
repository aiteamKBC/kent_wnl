import io
import json
from pathlib import Path
from django.test import SimpleTestCase
import ezdxf
from PIL import Image
from .engraving import layout, dxf_artwork, png_proof
from .nameplate_ornaments import ORNAMENTS, placement, validate_options
from .nameplate_templates import full_dxf, full_png


class NameplateOptionsTests(SimpleTestCase):
    def test_cad_manifest_matches_browser_and_all_slots_stay_inside_plate(self):
        browser = Path(__file__).resolve().parents[3] / 'frontend/src/lib/nameplateOrnaments.json'
        self.assertEqual(json.loads(browser.read_text())['ornaments'], list(ORNAMENTS.values()))
        self.assertEqual(len(ORNAMENTS), 57)
        for key in ORNAMENTS:
            for w, h in [(200, 60), (250, 30), (120, 70)]:
                paths, (x, y, tw, th) = placement(key, w, h)
                self.assertTrue(paths)
                for points in paths:
                    for px, py in points:
                        self.assertTrue(0 <= px <= w and 0 <= py <= h, key)
                self.assertTrue(0 <= x < x+tw <= w and 0 <= y < y+th <= h)

    def test_validation_rejects_invalid_values(self):
        for options in [{'font_scale': 'nan'}, {'font_scale': 9}, {'font_scale': .6}, {'font_scale': 'bad'}, {'plate_color': 'red'}, {'ornament': 'missing'}]:
            with self.assertRaises(ValueError): validate_options(options)

    def test_font_size_changes_geometry_and_legacy_defaults_are_identical(self):
        details = {'line1': 'Ahmed', 'line2': 'Director', 'style': 'classic'}
        self.assertEqual(layout(details, 200, 60), layout({**details, 'font_scale': '1', 'ornament': 'none', 'plate_color': 'original'}, 200, 60))
        self.assertNotEqual(layout({**details, 'font_scale': '.7'}, 200, 60), layout({**details, 'font_scale': '1.3'}, 200, 60))

    def test_png_and_dxf_keep_ornaments_and_template_dimensions(self):
        details = {'line1': 'أحمد محمد', 'line2': 'المدير التنفيذي', 'style': 'naskh', 'engraving': 'black', 'plate_color': 'silver', 'font_scale': '1.15', 'ornament': 'cad-55'}
        raw = full_dxf('velora', details)
        doc = ezdxf.read(io.StringIO(raw.decode()))
        self.assertEqual(doc.units, ezdxf.units.MM)
        self.assertTrue(doc.modelspace().query('*[layer=="CUSTOMER_ORNAMENT"]'))
        self.assertEqual(doc.header['$PROJECTNAME'], 'Plate: silver')
        image = Image.open(io.BytesIO(full_png('velora', details)))
        self.assertEqual(image.getpixel((0, 0))[:3], (217, 221, 224))
        self.assertEqual(image.size, Image.open(io.BytesIO(full_png('velora', {**details, 'ornament': 'none'}))).size)
        simple = ezdxf.read(io.StringIO(dxf_artwork(details, 200, 60).decode()))
        self.assertTrue(simple.modelspace().query('*[layer=="CUSTOMER_ORNAMENT"]'))
        self.assertNotEqual(png_proof(details), png_proof({**details, 'ornament': 'none'}))

    def test_request_and_checkout_preserve_options(self):
        from apps.leads.request_details import PersonalizationDetails
        from .serializers import clean_personalization
        data = {'line1': 'Ahmed', 'plate_color': 'gold', 'font_scale': '1.2', 'ornament': 'cad-02'}
        serializer = PersonalizationDetails(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data['ornament'], 'cad-02')
        self.assertEqual(clean_personalization(data), data)
