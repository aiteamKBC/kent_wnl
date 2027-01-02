"""Read-only live checks. No order creation or customer information."""
import json
import time
import xml.etree.ElementTree as ET
from urllib.parse import urlencode
from urllib.request import urlopen

SITE = "https://www.kent-wnl.com"


def get(path):
    for attempt in range(3):
        try:
            with urlopen(SITE + path, timeout=12) as response:
                if not response.url.startswith(SITE + "/"):
                    raise ValueError("Unexpected redirect")
                return response.read(8_000_000)
        except OSError:
            if attempt == 2:
                raise
            time.sleep(3)


def check():
    health = json.loads(get("/api/health/"))
    if not health.get("ok") or health.get("db") != "up":
        raise RuntimeError("WNL health or database failed")
    if not json.loads(get("/api/shipping-zones/")):
        raise RuntimeError("No shipping zones")
    if "online" not in json.loads(get("/api/checkout-options/")):
        raise RuntimeError("Missing checkout options")
    if SITE + "/sitemap.xml" not in get("/robots.txt").decode():
        raise RuntimeError("Missing sitemap declaration")
    urls = {node.text for node in ET.fromstring(get("/sitemap.xml")).findall("{*}url/{*}loc")}
    for lang in ("ar", "en"):
        product = next((u for u in sorted(urls) if u.startswith(f"{SITE}/{lang}/products/")), None)
        if not product or SITE + "/" + lang not in urls:
            raise RuntimeError("Missing catalog in sitemap: " + lang)
        for path in ("/" + lang, product[len(SITE):], "/" + lang + "/checkout"):
            if b"<script" not in get(path):
                raise RuntimeError("Missing storefront: " + path)
            meta = json.loads(get("/api/seo/?" + urlencode({"path": path, "reviews": 1})))
            if meta["status"] != 200 or meta["canonical"] != SITE + path:
                raise RuntimeError("Invalid metadata: " + path)
            if ("noindex" in meta["robots"]) != path.endswith("/checkout"):
                raise RuntimeError("Unexpected indexing policy: " + path)
            if "/products/" in path and not any(p.get("@type") == "Product" and p.get("image") for p in meta["schema"]):
                raise RuntimeError("Product schema missing: " + path)
    print("WNL checks passed. URLs:", len(urls))


if __name__ == "__main__":
    check()
