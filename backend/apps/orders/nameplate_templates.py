"""Whole CAD nameplates from the customer's supplied, inch-based DXF sheet."""

import io
import json
from functools import lru_cache
from pathlib import Path

from .nameplate_ornaments import placement

import ezdxf
import numpy as np
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException
from fontTools.svgLib.path import SVGPath
from PIL import Image, ImageChops, ImageDraw, UnidentifiedImageError

from .engraving import COLORS, OutlinePen, layout, resolve_nameplate

TEMPLATE_DIR = Path(__file__).with_name("engraving_templates")
MANIFEST = json.loads((TEMPLATE_DIR / "manifest.json").read_text("utf8"))
TEMPLATES = MANIFEST["templates"]
TEMPLATE_CHOICES = [("", "بدون قالب محدد")] + [
    (
        key,
        f"{spec['number']:02} — {spec['label']} ({spec['width_mm']:g} × {spec['height_mm']:g} mm)",
    )
    for key, spec in TEMPLATES.items()
]


def selected_template(product, details):
    """Use a recorded selection or an explicitly mapped product, never guess a shape."""
    key = details.get("engraving_template", "")
    if key:
        return key if key in TEMPLATES else None
    if product is None:
        return None
    key = getattr(product, "engraving_template", "")
    if key:
        return key if key in TEMPLATES else None
    plate = resolve_nameplate(product)
    if plate:
        key = getattr(plate, "engraving_template", "") or MANIFEST["product_templates"].get(
            plate.slug
        )
        return key if key in TEMPLATES else None
    return None


def _simplify_pixel_contour(points):
    # Remove only collinear vertices: do not change the uploaded logo's silhouette.
    result = []
    for i, point in enumerate(points):
        before, after = points[i - 1], points[(i + 1) % len(points)]
        if (point[0] - before[0]) * (after[1] - point[1]) != (point[1] - before[1]) * (
            after[0] - point[0]
        ):
            result.append(point)
    return result


def _bitmap_contours(image):
    """Trace filled bitmap edges, retaining holes, with a bounded pixel resolution."""
    image = image.convert("RGBA")
    image.thumbnail((640, 640))
    rgba = np.asarray(image)
    gray = np.asarray(image.convert("L"))
    # Transparent logos may be white; alpha defines their silhouette. Opaque
    # uploads use their light background as the unengraved area.
    mask = rgba[:, :, 3] >= 128
    if not (rgba[:, :, 3] < 128).any():
        mask &= gray < 220
    if not mask.any():
        raise ValueError("الشعار فارغ أو فاتح جدًا للحفر. ارفعي نسخة داكنة واضحة.")
    padded = np.pad(mask, 1)
    neighbours = [padded[:-2, 1:-1], padded[1:-1, 2:], padded[2:, 1:-1], padded[1:-1, :-2]]
    edges = {}
    for side, neighbour in enumerate(neighbours):
        ys, xs = np.nonzero(mask & ~neighbour)
        for y, x in zip(ys.tolist(), xs.tolist(), strict=True):
            start, end = [
                ((x, y), (x + 1, y)),
                ((x + 1, y), (x + 1, y + 1)),
                ((x + 1, y + 1), (x, y + 1)),
                ((x, y + 1), (x, y)),
            ][side]
            edges.setdefault(start, []).append(end)
    if sum(map(len, edges.values())) > 160000:
        raise ValueError("الشعار معقد جدًا للتحويل الآلي. ارفعي نسخة SVG مبسطة.")
    contours = []
    while edges:
        start = next(iter(edges))
        point = start
        points = []
        # At a diagonal touch, prefer a right turn to keep the two filled regions apart.
        direction = None
        while True:
            points.append(point)
            ends = edges[point]
            if direction is not None and len(ends) > 1:

                def turn(end, point=point, direction=direction):
                    dx, dy = end[0] - point[0], end[1] - point[1]
                    cross = direction[0] * dy - direction[1] * dx
                    dot = direction[0] * dx + direction[1] * dy
                    return 0 if cross > 0 else 1 if dot > 0 else 2 if cross < 0 else 3

                ends.sort(key=turn, reverse=True)
            end = ends.pop()
            if not ends:
                del edges[point]
            direction = (end[0] - point[0], end[1] - point[1])
            point = end
            if point == start:
                break
        contour = _simplify_pixel_contour(points)
        if len(contour) >= 3:
            contours.append(contour)
    return contours


def logo_contours(file, name):
    """Private uploads only; never fetch a customer-controlled URL during export."""
    suffix = Path(name).suffix.lower()
    with file.open("rb") as source:
        raw = source.read(10 * 1024 * 1024 + 1)
    if len(raw) > 10 * 1024 * 1024:
        raise ValueError("ملف الشعار أكبر من الحد المسموح.")
    if suffix == ".svg":
        try:
            root = ElementTree.fromstring(raw, forbid_dtd=True)
        except (ElementTree.ParseError, DefusedXmlException) as error:
            raise ValueError("ملف SVG غير صالح.") from error
        allowed = {
            "svg",
            "g",
            "path",
            "rect",
            "circle",
            "ellipse",
            "line",
            "polyline",
            "polygon",
            "title",
            "desc",
            "metadata",
        }
        for node in root.iter():
            tag = node.tag.split("}")[-1]
            if any(
                name in node.attrib
                for name in (
                    "opacity",
                    "fill-opacity",
                    "clip-path",
                    "mask",
                    "filter",
                    "display",
                    "visibility",
                )
            ):
                raise ValueError(
                    "الشعار يستخدم مؤثرات عرض؛ ارفعي نسخة PNG بخلفية شفافة للحفاظ على شكله."
                )
            if (
                tag not in allowed
                or node.get("style")
                or node.get("class")
                or node.get("stroke") not in (None, "none")
            ):
                raise ValueError(
                    "لتحويل هذا الشعار بدقة، ارفعي نسخة PNG بخلفية شفافة أو SVG بمسارات ممتلئة بلا مؤثرات."
                )
            if tag in ("svg", "g") and node.get("transform"):
                raise ValueError("صدّري الشعار كـ SVG بمسارات مسطحة أو PNG للحفاظ على مواضعه.")
            if node.get("fill") in ("none", "white", "#fff", "#ffffff"):
                raise ValueError(
                    "الشعار يحتوي طبقات شفافة أو بيضاء؛ استخدمي PNG بخلفية شفافة لتحديد مناطق الحفر بدقة."
                )
        pen = OutlinePen(None)
        try:
            SVGPath.fromstring(raw).draw(pen)
        except (ValueError, TypeError) as error:
            raise ValueError("مسارات SVG غير صالحة. ارفعي نسخة PNG واضحة.") from error
        contours = pen.contours
    elif suffix in (".png", ".jpg", ".jpeg"):
        try:
            with Image.open(io.BytesIO(raw)) as image:
                if image.width * image.height > 16000000:
                    raise ValueError("أبعاد صورة الشعار كبيرة جدًا. ارفعي نسخة أصغر.")
                contours = _bitmap_contours(image)
        except (UnidentifiedImageError, OSError) as error:
            raise ValueError("صورة الشعار غير صالحة.") from error
    else:
        raise ValueError("الشعار المرفق يحتاج نسخة PNG أو JPG أو SVG لإضافته إلى ملف الحفر الكامل.")
    if not contours:
        raise ValueError("لم يتم العثور على مسارات قابلة للحفر داخل الشعار.")
    return contours


def quote_logos(quote):
    return [
        (a.file, a.original_name)
        for a in quote.attachments.all()
        if a.original_name != "nameplate-preview.png"
    ]


def _fit(contours, x, y, width, height):
    points = [p for c in contours for p in c]
    left, right = min(p[0] for p in points), max(p[0] for p in points)
    top, bottom = min(p[1] for p in points), max(p[1] for p in points)
    scale = min(width / max(right - left, 0.001), height / max(bottom - top, 0.001))
    dx, dy = x + (width - (right - left) * scale) / 2, y + (height - (bottom - top) * scale) / 2
    return [
        [(dx + (px - left) * scale, dy + (py - top) * scale) for px, py in contour]
        for contour in contours
    ]


def complete_artwork(key, details, logos=()):
    if key not in TEMPLATES:
        raise ValueError("حددي قالب النيم تاج الصحيح من إعدادات الطقم أولًا.")
    drawing = ezdxf.readfile(TEMPLATE_DIR / f"{key}.dxf")
    spec = TEMPLATES[key]
    x, bottom, width, height = spec["text_area_mm"]
    top = spec["height_mm"] - bottom - height
    if len(logos) > 3:
        raise ValueError("الحد الأقصى ثلاثة شعارات.")
    groups = []
    if logos:
        for index, (file, name) in enumerate(logos):
            contours = logo_contours(file, name)
            groups.append(
                (
                    "CUSTOMER_LOGO",
                    _fit(
                        contours,
                        x,
                        top + height * index / len(logos),
                        width * 0.23,
                        height * 0.9 / len(logos),
                    ),
                )
            )
        x += width * 0.28
        width *= 0.68
    for glyph in layout(details, width, height):
        groups.append(
            ("CUSTOMER_TEXT", [[(x + px, top + py) for px, py in contour] for contour in glyph])
        )
    for points in placement(details.get("ornament"), width, height)[0]:
        groups.append(("CUSTOMER_ORNAMENT", [[(x+px, top+py) for px, py in points]]))
    color = details.get("engraving", "black")
    for layer in ("CUSTOMER_TEXT", "CUSTOMER_LOGO", "CUSTOMER_ORNAMENT"):
        drawing.layers.new(
            layer, dxfattribs={"color": {"gold": 2, "silver": 8, "black": 7}.get(color, 7)}
        )
    for layer, contours in groups:
        for contour in contours:
            drawing.modelspace().add_lwpolyline(
                [(px, spec["height_mm"] - py) for px, py in contour],
                close=layer != "CUSTOMER_ORNAMENT",
                dxfattribs={"layer": layer},
            )
    return drawing, groups


def full_dxf(key, details, logos=()):
    drawing, _ = complete_artwork(key, details, logos)
    drawing.header["$PROJECTNAME"] = "Plate: " + details.get("plate_color", "original")
    result = io.StringIO()
    drawing.write(result)
    return result.getvalue().encode("utf8")


@lru_cache(maxsize=32)
def _template_paths(key):
    drawing = ezdxf.readfile(TEMPLATE_DIR / f"{key}.dxf")
    return [[(p.x, p.y) for p in entity.flattening(0.02)] for entity in drawing.modelspace()]


def full_png(key, details, logos=()):
    _, groups = complete_artwork(key, details, logos)
    spec = TEMPLATES[key]
    width, height = spec["width_mm"], spec["height_mm"]
    factor = min(8, 2400 / width, 1600 / height)
    pad = 16
    size = (round(width * factor) + pad * 2, round(height * factor) + pad * 2)
    image = Image.new("RGBA", size, {"gold": "#dcc26c", "silver": "#d9dde0"}.get(details.get("plate_color"), "white"))
    draw = ImageDraw.Draw(image)
    for points in _template_paths(key):
        draw.line(
            [(pad + x * factor, pad + (height - y) * factor) for x, y in points],
            fill="#222222",
            width=2,
        )
    mask = Image.new("1", size)
    for layer, contours in groups:
        if layer == "CUSTOMER_ORNAMENT":
            for points in contours:
                ImageDraw.Draw(mask).line([(pad+x*factor, pad+y*factor) for x,y in points], fill=1, width=max(1, round(factor*.12)))
            continue
        group_mask = Image.new("1", size)
        for contour in contours:
            part = Image.new("1", size)
            ImageDraw.Draw(part).polygon(
                [(pad + x * factor, pad + y * factor) for x, y in contour], fill=1
            )
            group_mask = ImageChops.logical_xor(group_mask, part)
        mask = ImageChops.logical_or(mask, group_mask)
    ink = Image.new("RGBA", size, COLORS.get(details.get("engraving"), COLORS["black"]))
    image.paste(ink, (0, 0), mask.convert("L"))
    result = io.BytesIO()
    image.save(result, "PNG")
    return result.getvalue()
