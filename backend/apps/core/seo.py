"""Shared metadata for the public HTML response and client-side navigation."""

import json
import re
from urllib.parse import parse_qs, urlsplit
from xml.etree.ElementTree import Element, SubElement, tostring

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.utils.translation import override
from django.views.decorators.http import require_safe

from apps.catalog.models import Collection, Product

from .models import Page, SiteSettings

BRAND = "Kent Fine Touch"
# The brand as visitors read it in the tab title: each page stays in one language.
BRAND_TITLE = {"ar": "كنت فاين تاتش", "en": BRAND}
PAGES = {
    "office-setup": (
        ("معاينة طقم المكتب على صورة مكتبك", "Preview a desk set on your own desk"),
        (
            "اختر طقم مكتب ثم التقط أو ارفع صورة مكتبك لمعاينة الطقم عليه، للأطقم المتاحة للتجربة.",
            "Choose an eligible desk set, then take or upload a desk photo to preview the set in your space.",
        ),
    ),
    "": (
        ("أطقم وإكسسوارات مكاتب في مصر", "Executive desk sets and accessories in Egypt"),
        (
            "اختر طقم مكتب متناسقًا أو قارن بين منظمات المكتب وحوامل الأقلام ولوحات الأسماء من كنت فاين تاتش في مصر. استكشف أيضًا خيارات الهدايا للشركات.",
            "Find a matching desk set or compare individual organisers, pen holders and nameplates from Kent Fine Touch in Egypt. Explore corporate gift options.",
        ),
    ),
    "sets": (
        ("أطقم إكسسوارات مكاتب خشب وجلد", "Wood and leather desk accessory sets"),
        (
            "تصفح أطقم المكاتب الخشبية والجلدية من كنت، وقارن القطع والتشطيبات لاختيار الطقم المناسب لمساحة عملك.",
            "Browse Kent wood and leather desk sets. Compare pieces and finishes to find the right set for your workspace.",
        ),
    ),
    "products": (
        ("إكسسوارات مكتبية ومنظمات مكتب في مصر", "Desk accessories and organisers in Egypt"),
        (
            "اكتشف قطع المكاتب من كنت: قواعد المكتب وحوامل الأقلام ولوحات الأسماء والصواني، بتشطيبات متنوعة.",
            "Discover Kent desk pads, pen holders, nameplates and trays in a choice of coordinated finishes.",
        ),
    ),
    "collections": (
        ("مجموعات أطقم المكاتب وإكسسواراتها", "Desk set and accessory collections"),
        (
            "استكشف مجموعات كنت للمكاتب التنفيذية وتعرف على خامات كل مجموعة وتشطيباتها وقطعها المتناسقة.",
            "Explore Kent executive desk collections, their materials, finishes and coordinating accessories.",
        ),
    ),
    "personalization": (
        ("لوحات أسماء مكتبية بالاسم أو الشعار", "Personalized desk nameplates and logos"),
        (
            "صمم لوحة اسمك مع كنت بنقش ذهبي أو فضي أو أسود على اللوحة الأصلية، واختر الاسم والمسمى أو الشعار مع مراجعة التصميم قبل التنفيذ.",
            "Personalize your Kent nameplate with gold, silver or black lettering on its original plate. Add your name, title or logo, with artwork reviewed before production.",
        ),
    ),
    "corporate": (
        ("هدايا مكتبية للشركات في مصر", "Corporate desk gifts in Egypt"),
        (
            "تبحث عن هدايا مكتبية لفريقك أو عملائك؟ حدّد عدد الأطقم المطلوبة وتواصل مع كنت لمناقشة التشطيبات وإضافة شعار الشركة إلى لوحات الأسماء.",
            "Choose desk gifts for clients or staff in Egypt. Tell Kent how many sets you need and discuss finishes and custom nameplates with your company logo.",
        ),
    ),
    "about": (
        ("عن كنت وصناعة إكسسوارات المكاتب", "About Kent and our desk accessories"),
        (
            "تعرف على كنت فاين تاتش ومجموعاتها من إكسسوارات المكاتب التنفيذية الخشبية والجلدية وتفاصيل التخصيص.",
            "Discover Kent Fine Touch and its wood and leather executive desk accessories and personalization options.",
        ),
    ),
    "catalogue": (
        ("كتالوج أطقم المكاتب والإكسسوارات", "Desk set and accessory catalogue"),
        (
            "استعرض كتالوج أطقم كنت المكتبية: المجموعات والتشطيبات وتفاصيل القطع في مكان واحد.",
            "Browse the Kent desk set catalogue: collections, finishes and piece details in one place.",
        ),
    ),
    "contact": (
        ("التواصل وطلبات المكاتب والشركات", "Contact Kent for desk sets and corporate orders"),
        (
            "تواصل مع فريق كنت للاستفسار عن أطقم المكاتب والقطع والتخصيص وطلبات الشركات في مصر.",
            "Contact Kent for help with desk sets, accessories, personalization and corporate orders in Egypt.",
        ),
    ),
}
PRIVATE_PATHS = {
    "orders",
    "cart",
    "checkout",
    "checkout/result",
    "legal/privacy",
    "legal/terms",
    "legal/shipping-returns",
}


def origin():
    return settings.SITE_URL.rstrip("/")


def absolute(path):
    if urlsplit(path).scheme in {"http", "https"}:
        return path
    return origin() + "/" + path.lstrip("/")


def clean(text):
    return " ".join(strip_tags(text or "").split())


def excerpt(text):
    text = clean(text)
    if len(text) <= 170:
        return text
    return (text[:169].rsplit(" ", 1)[0] or text[:169]).rstrip("،.,") + "…"


def collection_label(collection, lang):
    label = clean(collection.name)
    # Distinguish collections with identical localized display names.
    variants = {
        "lilac-brown": "بني", "lilac": "أسود", "trust-black": "أسود",
        "silver": "فضي", "trust": "زيتي", "trust-brown": "بني محمر",
        "lilac-brown-clock": "بني بساعة", "lilac-clock": "أسود بساعة",
    }
    if lang == "ar" and label in ("تراست", "ليلك") and collection.slug in variants:
        return f"{label} {variants[collection.slug]}"
    if lang == "en" and collection.slug == "leyenda-brown-base" and label == "Leyenda Brown":
        return "Leyenda Brown with Two Pens"
    return label


DESK_DETAILS = {
    "desk-pads": ("قارن مساحة الكتابة بمقاس سطح مكتبك، ونسّق لون القاعدة مع باقي القطع.",
                  "Compare the writing area with your desktop and match the finish to your other accessories."),
    "nameplates": ("شاهد تصميم الحامل وكيف ينسجم مع بقية قطع المكتب.",
                   "Explore the holder design and see how it pairs with the other pieces on your desk."),
    "pen-holders": ("رتّب أدوات الكتابة في متناول يدك واختر تشطيبًا ينسجم مع مكتبك.",
                    "Keep writing tools within reach and compare finishes with the rest of your desk set."),
    "trays-files": ("نظّم الأوراق والمستندات على سطح المكتب وقارن بين تصاميم الصواني.",
                    "Sort paperwork on your desk and compare document tray designs in the collection."),
    "boxes": ("قارن تصميم القطعة وتشطيبها بباقي قطع المجموعة قبل اختيارها لمكتبك.",
              "Compare the design and finish with the rest of the collection before choosing a piece for your desk."),
}


def product_copy(product, lang):
    ar = lang == "ar"
    name = clean(product.name)
    suffix = " — " + product.collection.slug
    if name.endswith(suffix):
        name = name[:-len(suffix)]
    group = collection_label(product.collection, lang)
    if product.is_full_set:
        stem = re.sub(r"^طقم (?:مكتب )?" if ar else r" (?:Desk )?Set$", "", name, flags=re.I)
        if group.casefold().startswith(stem.casefold()):
            stem = group
        n = product.piece_count
        if ar:
            unit = "قطع" if n and 3 <= n <= 10 else "قطعة"
            label = f"طقم مكتب {stem}" + (f" من {n} {unit}" if n else "")
        else:
            label = f"{stem} " + (f"{n}-piece " if n else "") + "Desk Set"
    elif product.collection.slug == "reference-accessories":
        label = name
        if name in ("حامل اسم هاند ميد فاخر", "Luxury Handmade Nameplate") and product.slug in (
            "handmade-gold-nameplate", "handmade-brown-nameplate"
        ):
            gold = product.slug == "handmade-gold-nameplate"
            if ar:
                label = "حامل اسم مكتبي يدوي باللون " + ("الذهبي" if gold else "البني")
            else:
                label = ("Gold-tone" if gold else "Brown") + " handmade desk nameplate"
    elif product.slug in ("leyenda-brown-oval-nameplate", "leyenda-brown-nameplate"):
        oval = product.slug == "leyenda-brown-oval-nameplate"
        if ar:
            shape = "بيضاوية" if oval else "مستطيلة"
            label = f"حامل لوحة اسم لييندا بني بقاعدة {shape}"
        else:
            base = "an oval" if oval else "a rectangular"
            label = f"Leyenda Brown nameplate holder with {base} base"
    elif group.casefold() in name.casefold():
        label = name
    else:
        label = f"{name} من مجموعة {group}" if ar else f"{group} {name}"
    title = clean(getattr(product, f"seo_title_{lang}")) or label
    custom = clean(getattr(product, f"seo_description_{lang}"))
    if custom:
        return title, custom
    detail = clean(product.short_description) or clean(product.description)
    if product.can_personalize:
        engraving = ("خصّص لوحة الاسم بنقش ذهبي أو فضي أو أسود." if ar else
                     "Personalize the nameplate with gold, silver or black engraving.")
        detail = f"{engraving} {detail}"
    elif not detail:
        if product.is_full_set:
            detail = ("استعرض قطع الطقم وقارن تنسيقها مع مساحة مكتبك." if ar else
                      "Explore the pieces in this set and see how they fit your desk layout.")
        else:
            detail = DESK_DETAILS.get(product.product_type.slug, (
                "شاهد تفاصيل القطعة وقارنها بإكسسوارات المكتب من المجموعة نفسها.",
                "See the details and compare matching desk accessories from the same collection.",
            ))[0 if ar else 1]
    return title, excerpt(f"{label}. {detail}")


def product_images(product):
    """Use the public gallery for the default finish, never the site-wide logo."""
    visible = [photo for photo in product.images.all() if photo.is_visible]
    preferred = [p for p in visible if p.finish_id in (None, product.default_finish_id)]
    urls = []
    for photo in sorted(preferred or visible, key=lambda p: not p.is_primary):
        src = photo.get_url()
        if src:
            urls.append(src)
    if product.card_image:
        urls.append(product.card_image.url)
    result = []
    for src in urls:
        try:
            parts = urlsplit(src)
            if parts.scheme and parts.scheme not in ("http", "https"):
                continue
            if parts.username or parts.password or src.startswith("//"):
                continue
            url = absolute(src)
            parsed = urlsplit(url)
            if not parsed.hostname or parsed.path.startswith("/media/private/"):
                continue
        except ValueError:
            continue
        if url not in result:
            result.append(url)
    return result[:8]


def offer_terms(product, lang):
    from django.db.models import Max
    from apps.orders.models import ShippingZone
    from apps.orders.protection import current_policy

    terms = {}
    maximum = ShippingZone.objects.filter(is_active=True).aggregate(cost=Max("fee_egp"))["cost"]
    if maximum is not None and maximum >= 0 and product.in_stock:
        terms["shippingDetails"] = {
            "@type": "OfferShippingDetails",
            "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "EG"},
            "shippingRate": {"@type": "MonetaryAmount", "currency": "EGP", "maxValue": f"{maximum:.2f}"},
            "deliveryTime": {
                "@type": "ShippingDeliveryTime",
                "handlingTime": {"@type": "QuantitativeValue", "minValue": 1, "maxValue": 1, "unitCode": "DAY"},
                "transitTime": {"@type": "QuantitativeValue", "minValue": 3, "maxValue": 3, "unitCode": "DAY"},
            },
        }
    # The catalog offer is the base item. Optional engraving is chosen at checkout.
    # The localized policy explains exclusions for engraved and custom orders.
    policy = current_policy()
    if policy["days"] > 0:
        terms["hasMerchantReturnPolicy"] = {
            "@type": "MerchantReturnPolicy",
            "applicableCountry": "EG",
            "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
            "merchantReturnDays": policy["days"],
            "returnFees": "https://schema.org/FreeReturn",
            "description": policy["body_" + lang],
        }
    return terms


def product_reviews(product):
    from django.db.models import Avg, Count
    from apps.reviews.models import ReviewKind

    ratings = product.reviews.filter(
        kind=ReviewKind.ORDER, is_published=True, consent_display=True, rating__range=(1, 5)
    )
    stats = ratings.aggregate(total=Count("pk"), mean=Avg("rating"))
    if not stats["total"]:
        return {}
    result = {"aggregateRating": {
        "@type": "AggregateRating", "ratingCount": stats["total"],
        "ratingValue": round(stats["mean"], 2), "bestRating": 5, "worstRating": 1,
    }}
    comments = ratings.filter(comment__regex=r"\S", author_name__regex=r"\S").order_by(
        "-created_at", "-pk"
    ).values("author_name", "rating", "comment", "created_at")[:5]
    reviews = [{
        "@type": "Review",
        "author": {"@type": "Person", "name": row["author_name"].strip()},
        "datePublished": row["created_at"].date().isoformat(),
        "reviewBody": row["comment"].strip(),
        "reviewRating": {"@type": "Rating", "ratingValue": row["rating"], "bestRating": 5},
    } for row in comments]
    if reviews:
        result["review"] = reviews
    return result


def metadata(path, *, show_reviews=False):
    parts = urlsplit(path)
    match = re.fullmatch(r"/(ar|en)(?:/(.*?))?/?", parts.path)
    lang, route = (
        (match.group(1), (match.group(2) or "").rstrip("/")) if match else ("ar", "__missing__")
    )
    index = 0 if lang == "ar" else 1
    canonical = absolute(f"/{lang}" + (f"/{route}" if route != "" else ""))
    title, description = PAGES.get(route, PAGES[""])
    title, description = title[index], description[index]
    status = 200
    indexable = route in PAGES
    image = ""
    schema = []
    with override(lang):
        site = SiteSettings.objects.first()
        if site and site.default_og_image:
            image = absolute(site.default_og_image.url)
        if route.startswith("products/"):
            product = (
                Product.objects.filter(slug=route[9:], is_active=True, collection__is_active=True)
                .select_related("collection", "product_type")
                .prefetch_related("images")
                .first()
            )
            if product:
                indexable = True
                title, description = product_copy(product, lang)
                gallery = product_images(product)
                if gallery:
                    image = gallery[0]
                item = {
                    "@context": "https://schema.org",
                    "@type": "Product",
                    "@id": canonical + "#product",
                    "name": product.name,
                    "description": clean(description),
                    "url": canonical,
                    "brand": {"@type": "Brand", "name": BRAND},
                }
                if gallery:
                    item["image"] = gallery
                if product.code:
                    item["sku"] = product.code
                price = product.public_price
                if product.can_buy_separately and price is not None and price > 0:
                    item["offers"] = {
                        "@type": "Offer",
                        "@id": canonical + "#offer",
                        "url": canonical,
                        "priceCurrency": "EGP",
                        "price": str(price),
                        "availability": "https://schema.org/"
                        + ("InStock" if product.in_stock else "OutOfStock"),
                        **offer_terms(product, lang),
                    }
                if show_reviews:
                    item.update(product_reviews(product))
                schema.append(item)
            else:
                status = 404
        elif route.startswith("collections/"):
            collection = Collection.objects.filter(slug=route[12:], is_active=True).first()
            if collection:
                indexable = True
                label = collection_label(collection, lang)
                title = clean(getattr(collection, f"seo_title_{lang}")) or (
                    f"مجموعة {label} للمكاتب" if lang == "ar" else f"{label} desk collection"
                )
                description = clean(getattr(collection, f"seo_description_{lang}"))
                if not description:
                    detail = clean(collection.descriptor) or clean(collection.story)
                    if detail:
                        intro = f"مجموعة {label} للمكتب" if lang == "ar" else f"{label} desk collection"
                        description = excerpt(f"{intro}. {detail}")
                    else:
                        description = (f"استكشف مجموعة {label} من كنت فاين تاتش وقارن تشطيبات القطع لتنسيق مكتبك."
                                       if lang == "ar" else f"Explore the {label} collection by Kent Fine Touch and compare finishes for your desk.")
                photo = collection.hero_image or collection.cover_image
                if photo:
                    image = absolute(photo.url)
            else:
                status = 404
        elif route == "about":
            page = Page.objects.filter(slug="about").first()
            if page:
                title = getattr(page, f"seo_title_{lang}") or title
                description = getattr(page, f"seo_description_{lang}") or description
        elif route not in PAGES and route not in PRIVATE_PATHS:
            status = 404
        elif route in PRIVATE_PATHS:
            title = (
                {
                    "cart": "سلة المشتريات",
                    "orders": "طلباتي",
                    "checkout": "إتمام الشراء",
                    "checkout/result": "نتيجة الطلب",
                }
                if lang == "ar"
                else {
                    "cart": "Shopping cart",
                    "orders": "My orders",
                    "checkout": "Checkout",
                    "checkout/result": "Order result",
                }
            ).get(route, BRAND_TITLE[lang])
            description = title
        if route == "":
            org = {
                "@context": "https://schema.org",
                "@type": "Organization",
                "name": BRAND,
                "url": origin(),
            }
            if site:
                org["sameAs"] = [
                    u for u in [site.facebook_url, site.instagram_url, site.linkedin_url] if u
                ]
                if site.phone:
                    org["telephone"] = site.phone
            schema.extend(
                [
                    org,
                    {
                        "@context": "https://schema.org",
                        "@type": "WebSite",
                        "name": BRAND,
                        "url": origin(),
                        "inLanguage": ["ar", "en"],
                    },
                ]
            )
    if status == 404:
        title = "الصفحة غير موجودة" if lang == "ar" else "Page not found"
        description = title
        indexable = False
    # Filter/search variants should not compete with the clean catalog URL.
    if set(parse_qs(parts.query)) & {
        "q",
        "finish",
        "sort",
        "type",
        "collection",
        "page",
        "personalizable",
    }:
        indexable = False
    if indexable and route:
        schema.append(
            {
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": "الرئيسية" if lang == "ar" else "Home",
                        "item": absolute(f"/{lang}"),
                    },
                    {"@type": "ListItem", "position": 2, "name": clean(title), "item": canonical},
                ],
            }
        )
    return {
        "title": clean(title) + " | " + BRAND_TITLE[lang],
        "description": excerpt(description),
        "canonical": canonical,
        "lang": lang,
        "image": image,
        "status": status,
        "robots": (
            "index,follow,max-image-preview:large"
            if indexable and settings.SEO_INDEXABLE
            else "noindex,follow"
        ),
        "alternates": (
            {code: absolute(f"/{code}" + (f"/{route}" if route else "")) for code in ("ar", "en")}
            if indexable
            else {}
        ),
        "schema": schema,
    }


@require_safe
def seo_api(request):
    path = request.GET.get("path", "/ar")
    if len(path) > 2048 or not path.startswith("/") or path.startswith("//"):
        return JsonResponse({"error": "Invalid public path"}, status=400)
    # Older storefront builds don't render the review section.
    return JsonResponse(metadata(path, show_reviews=request.GET.get("reviews") == "1"))


@require_safe
def robots(request):
    lines = ["User-agent: *"]
    if settings.SEO_INDEXABLE:
        lines += [
            f"Disallow: /{settings.ADMIN_PATH}/",
            "Allow: /api/seo/",
            "Allow: /api/products/",
            "Allow: /api/collections/",
            "Allow: /api/product-types/",
            "Allow: /api/finishes/",
            "Disallow: /api/",
            "Disallow: /media/private/",
            "Sitemap: " + absolute("/sitemap.xml"),
        ]
    else:
        lines += ["Disallow: /"]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain; charset=utf-8")


@require_safe
def sitemap(request):
    root = Element(
        "urlset",
        {
            "xmlns": "http://www.sitemaps.org/schemas/sitemap/0.9",
            "xmlns:xhtml": "http://www.w3.org/1999/xhtml",
        },
    )
    entries = [(route, None) for route in PAGES]
    entries += [
        (f"collections/{slug}", updated)
        for slug, updated in Collection.objects.filter(is_active=True).values_list(
            "slug", "updated_at"
        )
    ]
    entries += [
        (f"products/{slug}", updated)
        for slug, updated in Product.objects.filter(
            is_active=True, collection__is_active=True
        ).values_list("slug", "updated_at")
    ]
    for route, updated in entries:
        for lang in ("ar", "en"):
            entry = SubElement(root, "url")
            SubElement(entry, "loc").text = absolute(f"/{lang}" + (f"/{route}" if route else ""))
            if updated:
                SubElement(entry, "lastmod").text = updated.isoformat()
            for code in ("ar", "en", "x-default"):
                SubElement(
                    entry,
                    "xhtml:link",
                    {
                        "rel": "alternate",
                        "hreflang": code,
                        "href": absolute(
                            f"/{'ar' if code == 'x-default' else code}"
                            + (f"/{route}" if route else "")
                        ),
                    },
                )
    return HttpResponse(
        tostring(root, encoding="utf-8", xml_declaration=True), content_type="application/xml"
    )


@require_safe
def storefront(request, public_path=""):
    """Serve the Vite build with metadata in the initial HTML for all visitors."""
    index = settings.FRONTEND_DIST / "index.html"
    if not index.is_file():
        return HttpResponse("Build the storefront with: cd frontend && npm run build", status=503)
    data = metadata(
        "/"
        + public_path
        + ("?" + request.META["QUERY_STRING"] if request.META.get("QUERY_STRING") else "")
    )
    html = index.read_text(encoding="utf-8")
    html = re.sub(r"<title>.*?</title>", "", html, flags=re.S)
    html = re.sub(
        r"<html\b[^>]*>",
        f'<html lang="{data["lang"]}" dir="{"rtl" if data["lang"] == "ar" else "ltr"}" data-theme="dark">',
        html,
        count=1,
    )
    schema = (
        json.dumps(data["schema"], ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )
    head = render_to_string("seo/head.html", {**data, "schema_json": schema})
    html = html.replace("</head>", head + "</head>", 1)
    response = HttpResponse(html, status=data["status"])
    response["X-Robots-Tag"] = data["robots"]
    return response
