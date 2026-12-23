"""Read-only verification of live Linora API references and public image bytes."""

from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
from pathlib import Path
from urllib.request import urlopen

from PIL import Image
import requests

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://localhost:5173/api/"
MARKER = "/approved-20261223-r2"
urls = set()


def api(path):
    with urlopen(BASE + path, timeout=30) as response:
        return json.load(response)


def check_payload(payload):
    assert MARKER + ".webp" in payload["original"], payload
    urls.add(payload["original"])
    urls.update(payload["renditions"].values())


for slug in ("linora-set", "linora-desk-pad"):
    product = api(f"products/{slug}/?lang=ar")
    check_payload(product["card_image"])
    check_payload(product["images"][0])
    if slug == "linora-set":
        piece = next(row for row in product["components"] if row["slug"] == "linora-desk-pad")
        check_payload(piece["image"])
collection = api("collections/linora/?lang=ar")
check_payload(collection["cover_image"])
check_payload(collection["hero_image"])


def verify(url):
    response = requests.get(url, timeout=45)
    response.raise_for_status()
    image = Image.open(BytesIO(response.content)).convert("RGBA")
    assert image.getchannel("A").getextrema() == (0, 255)
    return {"url": url, "status": response.status_code, "bytes": len(response.content), "size": image.size, "transparent": True}


with ThreadPoolExecutor(max_workers=4) as pool:
    results = list(pool.map(verify, sorted(urls)))
assert len(results) == 10
(ROOT / ".qa/linora-storage-verification.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
print("PASS: live set, pad, cards, component and collection references; 10 public images/renditions load with transparency.")
