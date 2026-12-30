"""Create SVG display frames around untouched set cutouts and their shadows."""

import base64
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "frontend/src/lib"
ASSETS = ROOT / "frontend/src/assets"
OUTPUT = ASSETS / "set-frames"
WIDTH, HEIGHT = 1000, 700
AREA, MAX_WIDTH, MAX_HEIGHT, BASELINE = 340000, 880, 540, 610


def main(categories=False):
    output = ASSETS / "category-frames" if categories else OUTPUT
    canvas_width, canvas_height = (1000, 750) if categories else (WIDTH, HEIGHT)
    area, max_width, max_height, baseline = (250000, 880, 580, 640) if categories else (AREA, MAX_WIDTH, MAX_HEIGHT, BASELINE)
    export_name = "normalizedCategoryImages" if categories else "normalizedSetImages"
    catalogue = (LIB / "setStudioImages.ts").read_text(encoding="utf-8")
    keys = set(re.findall(r"'(products/[^']+)'", catalogue.split("export const setImageKeys")[1]))
    if categories:
        category_assets = {
            f"{slug}-studio-v1.webp" for slug in (
                "leyenda-desk-pad", "leyenda-black-nameplate", "leyenda-pen-stand",
                "leyenda-document-tray", "leyenda-tissue-box", "leyenda-phone-stand",
            )
        }
        records = json.loads((ASSETS / "product-cutouts/manifest.json").read_text(encoding="utf-8"))
        keys = {row["key"] for row in records if row["asset"] in category_assets}
        assert len(keys) == 6
    sources = {}
    for filename in ("setStudioImages.ts", "studioImages.ts"):
        text = (LIB / filename).read_text(encoding="utf-8")
        imports = dict(re.findall(r"import (\w+) from '(\.\./assets/[^']+\.(?:webp|png))'", text))
        for key, variable in re.findall(r"'(products/[^']+)': (\w+)", text):
            if key in keys and variable in imports:
                sources[key] = (LIB / imports[variable]).resolve()
    assert set(sources) == keys
    output.mkdir(exist_ok=True)
    manifest, imports, entries = [], [], []
    for index, (key, source) in enumerate(sorted(sources.items())):
        with Image.open(source) as image:
            width, height = image.size
            alpha = image.convert("RGBA").getchannel("A")
            visible = alpha.getbbox()
            bounds = alpha.point(lambda value: 255 if value >= 16 else 0).getbbox()
            # Extraction PNGs may contain nearly transparent background specks.
            # Measure the actual set, not those specks, while keeping PNG bytes intact.
            if source.suffix == '.png':
                visible = bounds
        left, top, right, bottom = bounds
        bw, bh = right - left, bottom - top
        scale = min(math.sqrt(area / (bw * bh)), max_width / bw, max_height / bh)
        x = canvas_width / 2 - (left + right) / 2 * scale
        y = baseline - bottom * scale
        # All visible pixels, including antialiased edges, must remain in frame.
        def inside(box):
            return (x + box[0] * scale >= 0 and y + box[1] * scale >= 0
                    and x + box[2] * scale <= canvas_width and y + box[3] * scale <= canvas_height)
        assert inside(visible), source
        shadow_folder = "set-shadows" if source.parent.name == "set-cutouts" else "product-contact-shadows"
        shadow = ASSETS / shadow_folder / source.name
        layers = []
        if shadow.exists():
            with Image.open(shadow) as image:
                assert image.size == (width, height)
                shadow_bounds = image.convert("RGBA").getchannel("A").getbbox()
            assert inside(shadow_bounds), shadow
            layers.append(shadow)
        layers.append(source)
        markup = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{canvas_width}" height="{canvas_height}" viewBox="0 0 {canvas_width} {canvas_height}">',
                  f'<g transform="translate({x:.8f} {y:.8f}) scale({scale:.8f})">']
        for layer in layers:
            data = base64.b64encode(layer.read_bytes()).decode("ascii")
            mime = 'png' if layer.suffix == '.png' else 'webp'
            markup.append(f'<image width="{width}" height="{height}" href="data:image/{mime};base64,{data}"/>')
        markup += ["</g>", "</svg>"]
        name = (source.stem if source.suffix == '.png' else key.split("/")[1]) + ".svg"
        target = output / name
        content = "\n".join(markup)
        if not target.exists() or target.read_text(encoding='utf-8') != content:
            temporary = target.with_suffix('.svg.tmp')
            temporary.write_text(content, encoding="utf-8")
            temporary.replace(target)
        imports.append(f"import frame{index} from '../assets/{output.name}/{name}'")
        entries.append(f"  '{key}': frame{index},")
        manifest.append({"key": key, "asset": name, "source": source.relative_to(ROOT).as_posix(),
                         "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                         "bounds": bounds, "visible_bounds": visible, "scale": scale,
                         "x": x, "y": y, "canvas": [canvas_width, canvas_height], "baseline": baseline,
                         "area": bw * bh * scale ** 2,
                         "shadow": shadow.relative_to(ROOT).as_posix() if shadow.exists() else None})
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (LIB / f"{export_name}.ts").write_text(
        "// Generated by scripts/build_set_frames.py. Original pixels are embedded unchanged.\n"
        + "\n".join(imports) + f"\n\nexport const {export_name}: Record<string, string> = {{\n"
        + "\n".join(entries) + "\n}\n", encoding="utf-8")
    print(f"Normalized {len(manifest)} {'categories' if categories else 'sets'}; original images untouched.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--categories", action="store_true")
    main(categories=parser.parse_args().categories)
