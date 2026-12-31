"""Fail deployment if the collected admin shell is missing or stale."""
import hashlib
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError
from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.management.base import BaseCommand, CommandError

class Command(BaseCommand):
    help = 'Verify collected admin assets; optionally check public URLs after deployment.'

    def add_arguments(self, parser):
        parser.add_argument('--base-url', help='Public site origin, e.g. https://www.kent-wnl.com')

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR) / 'static'
        names = [str(p.relative_to(root)).replace('\\', '/') for p in (root / 'admin/kent').rglob('*') if p.is_file()]
        names += ['brand/kent-home-sidebar-beige-v2.svg', 'brand/kent-approved-icon-v1.svg', 'unfold/css/styles.css', 'unfold/js/alpine/alpine.js']
        failures = []
        for name in names:
            source = finders.find(name)
            target = Path(settings.STATIC_ROOT) / name
            if not source or not target.is_file():
                failures.append(f'Missing collected asset: {name}')
            elif hashlib.sha256(Path(source).read_bytes()).digest() != hashlib.sha256(target.read_bytes()).digest():
                failures.append(f'Stale collected asset: {name}')
        if failures:
            raise CommandError('\n'.join(failures) + '\nRun collectstatic and publish STATIC_ROOT to /static/.')
        if options.get('base_url'):
            # Small public shell check; never touches authenticated or customer endpoints.
            public = ['brand/kent-home-sidebar-beige-v2.svg', 'admin/kent/kent-shell-v2.css', 'admin/kent/kent-header.css', 'admin/kent/kent-sidebar-tools.css', 'admin/kent/kent-overview.css', 'admin/kent/kent-overview-layout.css', 'admin/kent/kent-palette.css', 'admin/kent/kent-type.css', 'unfold/css/styles.css', 'unfold/fonts/material-symbols/styles.css']
            for name in public:
                url = options['base_url'].rstrip('/') + settings.STATIC_URL + name
                try:
                    with urlopen(Request(url, headers={'Cache-Control': 'no-cache'}), timeout=20) as response:
                        body = response.read()
                        if body != (Path(settings.STATIC_ROOT) / name).read_bytes():
                            failures.append(f'Public content differs: {name}')
                except (URLError, OSError) as error:
                    failures.append(f'Public asset unavailable: {name}: {error}')
        if failures:
            raise CommandError('\n'.join(failures))
        self.stdout.write(self.style.SUCCESS(f'Verified {len(names)} collected admin assets.'))
