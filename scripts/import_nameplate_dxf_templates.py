"""Extract individually reviewed template regions from the supplied CAD sheet.

The windows below refer to the 3100px overview generated from that exact sheet.
Only the model-name lettering inside each marked window is removed. Original
splines and ornament geometry are retained, converted from source inches to mm.
"""
import argparse
import json
from pathlib import Path

import ezdxf
from ezdxf import bbox
from ezdxf.math import Matrix44
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'backend/apps/orders/engraving_templates'
# id, display name, selection window, old-label window, safe text window (pixels).
REGIONS = [
    ('roseta', 'Roseta', (1825, 495, 2350, 715), (1950, 565, 2270, 650), (1870, 565, 2310, 665)),
    ('joooz', 'Joooz', (2365, 495, 2870, 705), (2480, 560, 2775, 650), (2415, 560, 2820, 655)),
    ('leyenda-1', 'Leyenda 1', (1835, 717, 2340, 913), (1935, 765, 2320, 855), (1880, 765, 2300, 865)),
    ('cardian', 'Cardian', (2380, 715, 2875, 915), (2480, 775, 2835, 860), (2420, 765, 2830, 865)),
    ('doba-2', 'Dubh 2', (1770, 925, 2440, 1055), (1960, 952, 2260, 1030), (1820, 965, 2390, 1030)),
    ('round-3', 'Round 3', (1840, 1060, 2360, 1250), (1870, 1110, 2340, 1235), (1890, 1120, 2310, 1210)),
    ('new-round-4', 'New round 4', (2370, 1060, 2875, 1250), (2500, 1130, 2770, 1185), (2410, 1120, 2835, 1205)),
    ('refin-lilac-6', 'Refin lilac 6', (1270, 1255, 1835, 1428), (1360, 1300, 1800, 1390), (1315, 1300, 1790, 1380)),
    ('refin-pens-5', 'Refin pens 5', (1845, 1255, 2348, 1428), (1895, 1295, 2330, 1395), (1890, 1300, 2305, 1380)),
    ('pelle-8', 'Pelle 8', (2455, 1320, 2995, 1498), (2630, 1375, 2840, 1450), (2500, 1370, 2950, 1445)),
    ('marron-7', 'Marron 7', (1770, 1430, 2430, 1595), (1920, 1470, 2290, 1550), (1820, 1480, 2380, 1550)),
    ('mahogany', 'Mahogmay', (1780, 1600, 2415, 1795), (1970, 1660, 2320, 1750), (1830, 1665, 2365, 1745)),
    ('lilac-9', 'Lilac 9', (2420, 1600, 3060, 1795), (2630, 1665, 2860, 1745), (2470, 1665, 3010, 1745)),
    ('walnut', 'Walnut / طقم الجوز', (1200, 1820, 1705, 2055), (1220, 1840, 1695, 1995), (1250, 1865, 1660, 1980)),
    ('velora', 'Velora / فلورا', (1820, 1845, 2445, 2065), (1880, 1855, 2420, 1995), (1875, 1890, 2395, 1990)),
    ('linora', 'Linora / لينورا', (2515, 1855, 3005, 2035), (2555, 1890, 2980, 1980), (2560, 1895, 2960, 1995)),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    doc = ezdxf.readfile(args.source)
    if doc.units != ezdxf.units.IN:
        raise ValueError('Expected the reviewed inch-based reference sheet.')
    entities = list(doc.modelspace())
    extent = bbox.extents(entities, fast=True)
    scale = 3000 / extent.size.x
    def pixel(point):
        return (50 + (point.x - extent.extmin.x) * scale, 50 + (extent.extmax.y - point.y) * scale)
    records = []
    for entity in entities:
        bounds = bbox.extents([entity], fast=True)
        left, bottom = pixel(bounds.extmin)
        right, top = pixel(bounds.extmax)
        records.append((entity, (left, top, right, bottom)))
    def inside(box, region):
        return box[0] >= region[0] and box[1] >= region[1] and box[2] <= region[2] and box[3] <= region[3]
    DEST.mkdir(parents=True, exist_ok=True)
    previews = ROOT / 'output/nameplate-dxf-reference'
    previews.mkdir(parents=True, exist_ok=True)
    manifest = {'source': args.source.name, 'source_units': 'inches', 'units': 'mm', 'templates': {}, 'product_templates': {'velora-nameplate': 'velora'}}
    sheet = Image.new('RGB', (1600, 4 * 310), '#f5f0e8')
    sheet_draw = ImageDraw.Draw(sheet)
    for number, (key, label, region, old_label, safe) in enumerate(REGIONS, 1):
        selected = [e for e, box in records if inside(box, region) and not inside(box, old_label)]
        removed = sum(inside(box, region) and inside(box, old_label) for _, box in records)
        if not selected or not removed:
            raise ValueError(f'Empty region or no removed label: {key}')
        bounds = bbox.extents(selected, fast=True)
        matrix = Matrix44.chain(Matrix44.translate(-bounds.extmin.x, -bounds.extmin.y, 0), Matrix44.scale(25.4))
        drawing = ezdxf.new('R2010'); drawing.units = ezdxf.units.MM
        drawing.layers.new('NAMEPLATE_TEMPLATE', dxfattribs={'color': 7})
        for entity in selected:
            copy = entity.copy(); copy.transform(matrix); copy.dxf.layer = 'NAMEPLATE_TEMPLATE'
            drawing.modelspace().add_entity(copy)
        drawing.saveas(DEST / f'{key}.dxf')
        width, height = bounds.size.x * 25.4, bounds.size.y * 25.4
        left = (extent.extmin.x + (safe[0]-50)/scale - bounds.extmin.x)*25.4
        bottom = (extent.extmax.y - (safe[3]-50)/scale - bounds.extmin.y)*25.4
        text_width, text_height = (safe[2]-safe[0])/scale*25.4, (safe[3]-safe[1])/scale*25.4
        if not (0 <= left < left+text_width <= width and 0 <= bottom < bottom+text_height <= height):
            raise ValueError(f'Text area outside template: {key}')
        manifest['templates'][key] = {'label': label, 'number': number, 'width_mm': round(width, 3), 'height_mm': round(height, 3), 'text_area_mm': [round(v, 3) for v in (left, bottom, text_width, text_height)], 'entities': len(selected), 'removed_label_entities': removed}
        img = Image.new('RGB', (760, 340), 'white'); draw = ImageDraw.Draw(img)
        s = min(710/width, 290/height)
        dx, dy = (760-width*s)/2, (340-height*s)/2
        for entity in drawing.modelspace():
            points = [(dx+p.x*s, dy+(height-p.y)*s) for p in entity.flattening(.02)]
            draw.line(points, fill='#29231e', width=2)
        img.save(previews / f'{key}.png')
        img.thumbnail((380, 245))
        x, y = ((number-1)%4)*400, ((number-1)//4)*310
        sheet.paste(img, (x+(400-img.width)//2, y+35))
        sheet_draw.text((x+16,y+10), f'{number:02}  {key}', fill='#29231e')
        sheet_draw.text((x+16,y+280), f'{width:.1f} x {height:.1f} mm', fill='#29231e')
    (DEST/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n', encoding='utf8')
    sheet.save(previews/'templates-numbered.png')
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
