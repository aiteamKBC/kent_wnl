"""Shaped Arabic/Latin outlines shared by PNG proof and millimetre DXF export."""
from .nameplate_ornaments import placement, validate_options

import io
import json
import re
from functools import lru_cache
from pathlib import Path

import ezdxf
import uharfbuzz as hb
from bidi.algorithm import get_display
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageDraw

FONT_DIR = Path(__file__).with_name('engraving_fonts')
STYLES = json.loads((FONT_DIR / 'manifest.json').read_text('utf8'))
COLORS = {'gold': '#d2ad6a', 'silver': '#c0c5ce', 'black': '#151515'}
ARABIC = re.compile(r'[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff]+')


class OutlinePen(BasePen):
    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.contours = []
        self.current = []

    def _moveTo(self, point):
        self.current = [point]

    def _lineTo(self, point):
        self.current.append(point)

    def _qCurveToOne(self, control, end):
        start = self._getCurrentPoint()
        for i in range(1, 33):
            t = i / 32; u = 1-t
            self.current.append(tuple(u*u*start[j]+2*u*t*control[j]+t*t*end[j] for j in (0, 1)))

    def _curveToOne(self, first, second, end):
        start = self._getCurrentPoint()
        for i in range(1, 49):
            t = i / 48; u = 1-t
            self.current.append(tuple(u**3*start[j]+3*u*u*t*first[j]+3*u*t*t*second[j]+t**3*end[j] for j in (0, 1)))

    def _closePath(self):
        if len(self.current) >= 3:
            self.contours.append(self.current)
        self.current = []

    def _endPath(self):
        self._closePath()


@lru_cache(maxsize=40)
def load_font(filename):
    raw = (FONT_DIR / filename).read_bytes()
    tt = TTFont(io.BytesIO(raw))
    font = hb.Font(hb.Face(raw))
    hb.ot_font_set_funcs(font)
    return tt, font


class UnsupportedText(ValueError):
    def __init__(self):
        super().__init__("الخط لا يدعم النص. اختر خطًا آخر. / Choose a font that supports this text.")


def validate_letters(style, name, title=""):
    shaped_line(name, style, "name", check_only=True)
    shaped_line(title, style, "title", check_only=True)


def shaped_line(text, style, line='name', *, check_only=False):
    if not text.strip(): return []
    script = 'ar' if ARABIC.search(text) else 'en'
    tt, font = load_font(STYLES[style][f'{script}_{line}'])
    try:
        visual = get_display(text)
    except AssertionError as exc:
        raise UnsupportedText() from exc
    # Bidi establishes visual run order; HarfBuzz joins Arabic in logical run order.
    runs = re.split(f'({ARABIC.pattern})', visual)
    if not check_only:
        glyphs = tt.getGlyphSet()
        order = tt.getGlyphOrder()
    visible = False
    output = []; cursor = 0
    for run in runs:
        if not run: continue
        arabic = bool(ARABIC.fullmatch(run))
        buffer = hb.Buffer(); buffer.add_str(run[::-1] if arabic else run)
        buffer.guess_segment_properties(); buffer.direction = 'rtl' if arabic else 'ltr'
        hb.shape(font, buffer)
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
            if info.codepoint == 0:
                raise UnsupportedText()
            extents = font.get_glyph_extents(info.codepoint)
            if extents and extents.width and extents.height:
                visible = True
            if check_only:
                continue
            pen = OutlinePen(glyphs); glyphs[order[info.codepoint]].draw(pen)
            output.append([[(x+cursor+position.x_offset, y+position.y_offset) for x, y in contour] for contour in pen.contours])
            cursor += position.x_advance
    if not visible:
        raise UnsupportedText()
    return output


def layout(details, width, height):
    font_scale = validate_options(details)
    _, (text_x, text_y, width, height) = placement(details.get('ornament'), width, height)
    style = details.get('style', 'classic')
    if style not in STYLES: raise ValueError('خط الحفر غير معروف.')
    lines = [(details.get('line1', ''), 'name', .32 if details.get('line2') else .5, .42 if details.get('line2') else .75)]
    if details.get('line2'): lines.append((details['line2'], 'title', .76, .25))
    result = []
    for text, line, center, height_fraction in lines:
        glyphs = shaped_line(text, style, line)
        points = [point for glyph in glyphs for contour in glyph for point in contour]
        if not points: continue
        xs, ys = zip(*points); left, right, low, high = min(xs), max(xs), min(ys), max(ys)
        scale = min(width*.9/max(1, right-left), height*height_fraction/max(1, high-low))
        scale = min(scale * font_scale, width*.9/max(1, right-left), height*height_fraction*1.15/max(1, high-low))
        for glyph in glyphs:
            result.append([[(text_x+width/2+(x-(left+right)/2)*scale, text_y+height*center-(y-(low+high)/2)*scale) for x, y in contour] for contour in glyph])
    if not result: raise ValueError('اكتبي الاسم أولًا.')
    return result


def png_proof(details, width=200, height=60):
    factor = min(8, 2400/width, 1600/height)
    size = (max(1, round(width*factor)), max(1, round(height*factor)))
    mask = Image.new('1', size)
    for glyph in layout(details, width, height):
        glyph_mask = Image.new('1', size)
        for contour in glyph:
            part = Image.new('1', size)
            ImageDraw.Draw(part).polygon([(x*factor, y*factor) for x, y in contour], fill=1)
            glyph_mask = ImageChops.logical_xor(glyph_mask, part)
        mask = ImageChops.logical_or(mask, glyph_mask)
    stroke = ImageDraw.Draw(mask)
    for points in placement(details.get('ornament'), width, height)[0]:
        stroke.line([(x*factor, y*factor) for x, y in points], fill=1, width=max(1, round(factor*.12)))
    image = Image.new('RGBA', size, COLORS.get(details.get('engraving'), COLORS['gold']))
    image.putalpha(mask.convert('L'))
    output = io.BytesIO(); image.save(output, 'PNG')
    return output.getvalue()


def dxf_artwork(details, width, height):
    if not width or not height or not (1 <= width <= 1000 and 1 <= height <= 1000):
        raise ValueError('حددي عرض وارتفاع مساحة الحفر بالملليمتر واحفظي الطلب أولًا.')
    drawing = ezdxf.new('R2010'); drawing.units = ezdxf.units.MM
    color = details.get('engraving', 'gold')
    layer = f'ENGRAVE_{color.upper()}'
    drawing.layers.new(layer, dxfattribs={'color': {'gold': 2, 'silver': 8, 'black': 7}.get(color, 7)})
    for glyph in layout(details, width, height):
        for contour in glyph:
            drawing.modelspace().add_lwpolyline([(x, height-y) for x, y in contour], close=True, dxfattribs={'layer': layer})
    drawing.layers.new('CUSTOMER_ORNAMENT')
    for points in placement(details.get('ornament'), width, height)[0]:
        drawing.modelspace().add_lwpolyline([(x, height-y) for x, y in points], dxfattribs={'layer': 'CUSTOMER_ORNAMENT'})
    output = io.StringIO(); drawing.write(output)
    return output.getvalue().encode('utf8')


def resolve_nameplate(product):
    if not product.is_full_set:
        return product if product.product_type.slug == 'nameplates' else None
    pieces = list(product.components.filter(piece__product_type__slug='nameplates').select_related('piece__product_type')[:2])
    return pieces[0].piece if len(pieces) == 1 else None


def validated_details(product, details, finish):
    if not details: return details
    if details.get('style', 'classic') not in STYLES or details.get('engraving', 'gold') not in COLORS:
        raise ValueError('اختيار الخط أو لون النقش غير صالح.')
    if len(details.get('line1', '')) > 60 or len(details.get('line2', '')) > 100:
        raise ValueError('الاسم أو المسمى الوظيفي أطول من المساحة المتاحة.')
    plate = resolve_nameplate(product)
    if product.is_full_set and plate is None:
        raise ValueError('هذا الطقم ليس به لوحة اسم محددة للتخصيص.')
    if plate:
        if details.get('nameplate_product') and details['nameplate_product'] != plate.slug:
            raise ValueError('لوحة الاسم المختارة لا تتبع هذا الطقم.')
        images = plate.images.filter(is_visible=True).order_by('-is_primary', 'order', 'id')
        image = (images.filter(finish=finish).first() if finish else None) or images.first()
        details = {**details, 'nameplate_product': plate.slug,
                   'nameplate_image': image.get_url() if image else '', 'base_finish': finish.slug if finish else ''}
    # Fail validation before payment if the chosen font cannot shape the customer's text.
    layout(details, 200, 60)
    from .nameplate_templates import selected_template
    details = {**details, 'engraving_template': selected_template(product, {}) or ''}
    return details
