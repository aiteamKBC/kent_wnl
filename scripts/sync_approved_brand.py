"""Publish unchanged approved PNGs through browser display viewports.

No recoloring, raster processing or artwork regeneration. The SVG image embeds
the exact source bytes used by the React Wordmark. Versioned URLs avoid retaining
the old gold logo in browser/static caches.
"""
import base64
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'frontend/src/assets/brand'
STATIC = ROOT / 'backend/static/brand'
PUBLIC = ROOT / 'frontend/public'


def display_svg(source, viewport, width, height, background=''):
    encoded = base64.b64encode(source.read_bytes()).decode('ascii')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="{viewport}" overflow="hidden">'
            '<title>Kent Fine Touch</title>' + background +
            f'<image href="data:image/png;base64,{encoded}" width="2245" height="3179"/>'
            '</svg>\n')


def main():
    for theme, viewport, width, height in [
        ('dark', '504 1034 1237 835', 1237, 835),
        ('light', '430 1078 1385 937', 1385, 937),
    ]:
        source = SOURCE / f'kent-approved-on-{theme}.png'
        (STATIC / f'kent-approved-on-{theme}-v1.svg').write_text(
            display_svg(source, viewport, width, height), encoding='utf-8')
    icon = display_svg(SOURCE / 'kent-approved-on-dark.png', '464 792 1317 1317', 180, 180,
                       '<rect x="464" y="792" width="1317" height="1317" rx="150" fill="#211c16"/>')
    for path in [STATIC / 'kent-approved-icon-v1.svg', PUBLIC / 'kent-approved-icon-v1.svg']:
        path.write_text(icon, encoding='utf-8')
    # Original raster fallback for platforms that require PNG touch icons.
    shutil.copyfile(SOURCE / 'kent-approved-on-light.png', PUBLIC / 'kent-approved-touch-v1.png')


if __name__ == '__main__':
    main()
