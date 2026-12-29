"""Reviewed top-left CAD ornaments, shared with the browser preview (millimetres)."""
import json
import math
from pathlib import Path

ORNAMENTS = {o['id']: o for o in json.loads(Path(__file__).with_name('engraving_ornaments.json').read_text('utf8'))['ornaments']}


def validate_options(details):
    if details.get('plate_color', 'original') not in ('original', 'gold', 'silver'):
        raise ValueError('لون اللوحة غير صالح.')
    if details.get('ornament', 'none') not in ('none', *ORNAMENTS):
        raise ValueError('الزخرفة المختارة غير صالحة.')
    try:
        scale = float(details.get('font_scale', 1))
    except (TypeError, ValueError) as error:
        raise ValueError('حجم الخط غير صالح.') from error
    if not math.isfinite(scale) or not .7 <= scale <= 1.3:
        raise ValueError('حجم الخط يجب أن يكون بين 70% و130%.')
    return scale


def placement(key, width, height):
    item = ORNAMENTS.get(key)
    if not item:
        return [], (0, 0, width, height)
    corner = item['kind'] == 'corner'
    scale = min(width * (.12 if corner else .8) / item['width'], height * (.34 if corner else .18) / item['height'])
    w = item['width'] * scale
    paths = [[((width * .02 if corner else (width-w)/2) + x*scale, height*.02+y*scale) for x, y in points] for points in item['paths']]
    if corner:
        paths += [[(width-x, height-y) for x, y in points] for points in paths]
    text = (width*.16, 0, width*.68, height) if corner else (0, height*.25, width, height*.75)
    return paths, text
