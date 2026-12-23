"""Remove connected white backgrounds from the two approved original photographs.

No generation, recolouring, resampling or product pixel replacement is performed.
"""

from collections import deque
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "brand/source/linora-20261223"
OUT = ROOT / "frontend/src/assets/product-cutouts"


def prepare(slug, filename):
    source = SOURCE / filename
    original = Image.open(source).convert("RGB")
    width, height = original.size
    rgb = list(original.getdata())
    candidates = bytearray(
        min(pixel) >= 205 and max(pixel) - min(pixel) <= 28 for pixel in rgb
    )
    background = bytearray(width * height)
    queue = deque()
    for y in range(height):
        for x in (0, width - 1):
            queue.append(y * width + x)
    for x in range(width):
        queue.extend((x, (height - 1) * width + x))
    if slug == "linora-set":
        # Inspected white background gap enclosed by the nameplate and desk pad.
        queue.append(612 * width + 550)
    while queue:
        index = queue.popleft()
        if background[index] or not candidates[index]:
            continue
        background[index] = 1
        x, y = index % width, index // width
        if x:
            queue.append(index - 1)
        if x < width - 1:
            queue.append(index + 1)
        if y:
            queue.append(index - width)
        if y < height - 1:
            queue.append(index + width)
    alpha = Image.frombytes("L", original.size, bytes(0 if value else 255 for value in background))
    result = original.convert("RGBA")
    result.putalpha(alpha)
    # Trim only empty margins; preserve every product pixel at its original resolution.
    left, top, right, bottom = alpha.getbbox()
    box = (max(0, left - 16), max(0, top - 16), min(width, right + 16), min(height, bottom + 16))
    result = result.crop(box)
    target = OUT / f"{slug}-20261223.webp"
    result.save(target, "WEBP", lossless=True, exact=True, method=6)
    decoded = Image.open(target).convert("RGBA")
    assert decoded.tobytes() == result.tobytes(), "Lossless image verification failed"
    assert decoded.convert("RGB").tobytes() == original.crop(box).tobytes()
    return {
        "key": f"products/{slug}/approved-20261223-r2",
        "asset": target.name,
        "width": result.width,
        "height": result.height,
        "originalSha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "originalRgbPreserved": True,
        "reusedTransparent": False,
        "bytes": target.stat().st_size,
        "source": source.relative_to(ROOT).as_posix(),
        "crop": box,
    }


if __name__ == "__main__":
    records = [prepare("linora-set", "set-original.jpeg"), prepare("linora-desk-pad", "desk-pad-original.jfif")]
    (SOURCE / "processing.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(records, indent=2))
