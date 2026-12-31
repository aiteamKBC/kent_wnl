"""Read-only HTTPS checks for the deployed storefront. Does not follow redirects."""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
from xml.etree import ElementTree


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url):
    try:
        response = build_opener(NoRedirect).open(url, timeout=12)
    except HTTPError as error:
        response = error
    with response:
        body = response.read(5_000_001)
        if len(body) > 5_000_000:
            raise ValueError("response exceeds check limit")
        return response.status, response.headers, body.decode("utf-8-sig")


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def values(self, element, key, **match):
        return [a.get(key) for tag, a in self.tags if tag == element
                and all(a.get(k) == v for k, v in match.items())]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check(origin, slug, get=fetch):
    failures = []

    def verify(path, status, headers, body):
        missing = path.endswith("/kent-seo-missing-70481932")
        require(status == (404 if missing else 200), f"HTTP {status}")
        mime = headers.get_content_type()
        if path == "/robots.txt":
            require(mime == "text/plain", f"robots returned {mime}")
            rules = [line.split("#")[0].strip().lower() for line in body.splitlines()]
            require("user-agent: *" in rules, "missing global user agent")
            require(not any(re.fullmatch(r"disallow:\s*/", line) for line in rules), "blocked")
            require(f"sitemap: {origin}/sitemap.xml".lower() in rules, "wrong sitemap")
        elif path == "/sitemap.xml":
            require(mime in ("application/xml", "text/xml"), f"sitemap returned {mime}")
            require("<!DOCTYPE" not in body.upper(), "unexpected DTD")
            root = ElementTree.fromstring(body)
            ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
            require(root.tag == ns + "urlset", "wrong XML root")
            urls = {entry.findtext(ns + "loc") for entry in root}
            for url in urls:
                require(url and url.startswith(origin + "/"), "wrong sitemap origin")
                require(not re.search(r"/(cart|orders|checkout|admin)(/|$)", url), "private URL")
            require(all(origin + p in urls for p in pages), "missing localized URL")
        else:
            require(mime == "text/html", f"unexpected {mime}")
            doc = Tags()
            doc.feed(body)
            robots = doc.values("meta", "content", name="robots")
            require(len(robots) == 1 and robots[0], "missing or duplicate robots meta")
            expected = "noindex" if missing else "index"
            require(robots[0].split(",")[0] == expected, "wrong indexing directive")
            require(headers.get_all("X-Robots-Tag", []) == robots, "robots header mismatch")
            if missing:
                return
            require(doc.values("html", "lang") == [path[1:3]], "wrong language")
            require(doc.values("link", "href", rel="canonical") == [origin + path], "canonical")
            for code in ("ar", "en", "x-default"):
                target = origin + "/" + ("ar" if code == "x-default" else code) + path[3:]
                require(doc.values("link", "href", rel="alternate", hreflang=code) == [target], code)
            if "/products/" in path:
                blocks = re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', body, re.S)
                require(len(blocks) == 1, "missing or duplicate JSON-LD")
                items = json.loads(blocks[0])
                require(isinstance(items, list) and any(
                    isinstance(i, dict) and i.get("@type") == "Product" and i.get("url") == origin + path
                    for i in items), "missing matching product")

    pages = [f"/{lang}{suffix}" for lang in ("ar", "en") for suffix in ("", f"/products/{slug}")]
    for path in ["/robots.txt", "/sitemap.xml", *pages, "/en/products/kent-seo-missing-70481932"]:
        try:
            verify(path, *get(origin + path))
        except (ValueError, OSError, ElementTree.ParseError) as error:
            failures.append(f"{path}: {error}")
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--origin", default="https://www.kent-wnl.com")
    parser.add_argument("--slug", default="joooz-set")
    args = parser.parse_args()
    origin = args.origin.rstrip("/")
    parts = urlsplit(origin)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.path or parts.query or parts.fragment:
        parser.error("expected HTTPS origin")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.slug):
        parser.error("expected a public product slug")
    failures = check(origin, args.slug)
    print("\n".join(failures) if failures else "Public SEO OK")
    sys.exit(bool(failures))
