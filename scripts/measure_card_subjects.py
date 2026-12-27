"""Measure reference-photo subjects for CSS framing; never rewrite image pixels."""
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageOps

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / 'output/catalog-reference-20261227/plan.json'


def main():
    plan = json.loads(PLAN.read_text(encoding='utf8'))
    measurements = {}
    for product in plan['products']:
        for photo in product['images']:
            if photo['storage_name'] != product['primary'] and not any(
                part in photo['path'] for part in ('01_Full_Set', '02_Without_Dimensions')
            ):
                continue
            key = Path(photo['storage_name']).stem
            if key in measurements:
                continue
            with Image.open(Path(plan['source']) / photo['path']) as original:
                image = ImageOps.exif_transpose(original).convert('RGB')
                # The supplied originals have neutral near-white backgrounds.
                # Retain thin gold pens and pale objects, but ignore faint floor shadows.
                channel = ImageChops.darker(ImageChops.darker(*image.split()[:2]), image.split()[2])
                bounds = channel.point(lambda value: 255 if value < 230 else 0).getbbox()
                if bounds is None:
                    continue
                width, height = image.size
                side = max(width, height)
                x0, y0, x1, y1 = bounds
                # Include a safety margin for antialiased and pale edges.
                pad = side * .015
                x0, y0 = max(0, x0-pad), max(0, y0-pad)
                x1, y1 = min(width, x1+pad), min(height, y1+pad)
                measurements[key] = [round(value, 6) for value in (
                    (x0+(side-width)/2)/side, (y0+(side-height)/2)/side,
                    (x1+(side-width)/2)/side, (y1+(side-height)/2)/side,
                )]
    target = ROOT / 'frontend/src/lib/cardSubjectBounds.json'
    target.write_text(json.dumps(dict(sorted(measurements.items())), indent=2)+'\n', encoding='utf8')
    print(f'Measured {len(measurements)} photographs; no image files changed.')


if __name__ == '__main__':
    main()
