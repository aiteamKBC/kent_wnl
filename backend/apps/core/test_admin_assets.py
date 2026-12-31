import base64
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings
from django.conf import settings

class AdminAssetsTests(SimpleTestCase):
    def test_sidebar_logo_embeds_exact_home_source_and_filter(self):
        root = Path(settings.BASE_DIR)
        svg = (root / 'static/brand/kent-home-sidebar-beige-v2.svg').read_text(encoding='utf8')
        source = (root.parent / 'frontend/src/assets/brand/kent-client-dark-20261227.jpeg').read_bytes()
        self.assertIn(base64.b64encode(source).decode('ascii'), svg)
        self.assertIn('viewBox="170 105 1195 810"', svg)
        self.assertIn('flood-color="#dfc9a5"', svg)
        self.assertIn('22 0 -22 0 -0.12', svg)
        self.assertIn('kent-home-sidebar-beige-v2.svg', settings.UNFOLD['SITE_LOGO'](None))

    def test_collected_files_must_be_present_and_current(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            files = ['admin/kent/kent-shell-v2.css', 'brand/kent-home-sidebar-beige-v2.svg', 'brand/kent-approved-icon-v1.svg', 'unfold/css/styles.css', 'unfold/js/alpine/alpine.js']
            for name in files:
                file = root / 'static' / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(b'expected')
            with override_settings(BASE_DIR=root, STATIC_ROOT=root / 'collected'), patch('django.contrib.staticfiles.finders.find', side_effect=lambda name: str(root/'static'/name)):
                with self.assertRaisesMessage(CommandError, 'Missing collected asset'):
                    call_command('verify_admin_assets', stdout=io.StringIO())
                for name in files:
                    file = root / 'collected' / name
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.write_bytes(b'expected')
                call_command('verify_admin_assets', stdout=io.StringIO())
                (root/'collected'/files[0]).write_bytes(b'old release')
                with self.assertRaisesMessage(CommandError, 'Stale collected asset'):
                    call_command('verify_admin_assets', stdout=io.StringIO())
