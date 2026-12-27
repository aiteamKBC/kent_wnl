"""Read-only access to the reviewed barcode preparation snapshot."""
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.template.response import TemplateResponse
from django.views.decorators.http import require_GET
from django.core.paginator import Paginator
from django.urls import reverse
from .models import Product, CrystalProduct


@require_GET
def barcodes(request):
    if not (request.user.has_perm("catalog.view_pricestock") and request.user.has_perm("catalog.view_crystalproduct")):
        raise PermissionDenied
    rows = []
    counts = {"sets": 0, "pieces": 0, "crystals": 0}
    for obj in Product.objects.select_related("collection").prefetch_related("finishes").filter(collection__is_archived=False):
        kind = "sets" if obj.is_full_set else "pieces"
        counts[kind] += 1
        for finish in list(obj.finishes.all()) or [None]:
            sku = f"KFT-{'SET' if obj.is_full_set else 'PCS'}-{obj.pk:06d}"
            if finish:
                sku += f"-F{finish.pk:03d}"
            rows.append({"kind": kind, "name": obj.name, "code": obj.code, "sku": sku,
                         "finish": finish.name if finish else "—", "active": obj.is_active,
                         "dimensions": obj.dimensions or obj.measurements_text(), "materials": obj.materials,
                         "url": reverse(f"admin:catalog_{'deskset' if obj.is_full_set else 'piece'}_change", args=[obj.pk])})
    for obj in CrystalProduct.objects.all():
        counts["crystals"] += 1
        rows.append({"kind": "crystals", "name": obj.name_ar or obj.name_en, "code": "",
                     "sku": f"KFT-CRY-{obj.pk:06d}", "finish": obj.get_color_display(), "active": obj.is_active,
                     "dimensions": obj.dimensions_ar or obj.dimensions_en, "materials": obj.materials_ar or obj.materials_en,
                     "url": reverse("admin:catalog_crystalproduct_change", args=[obj.pk])})
    for row in rows:
        row["missing"] = [label for key, label in [("dimensions", "المقاسات"), ("materials", "الخامة")]
                          if not row[key]]
        if row["finish"] == "—":
            row["missing"].append("التشطيب")
    kind, q, state = request.GET.get("kind", ""), request.GET.get("q", "").strip(), request.GET.get("state", "")
    filtered = [r for r in rows if (not kind or r["kind"] == kind)
                and (not q or q.casefold() in " ".join(str(r[k]) for k in ("name", "code", "sku", "finish")).casefold())
                and (state != "missing" or r["missing"])]
    page = Paginator(filtered, 40).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return TemplateResponse(request, "admin/catalog/barcodes.html", {
        **admin.site.each_context(request), "title": "تجهيز الباركود",
        "page": page, "counts": counts, "total": sum(counts.values()), "q": q,
        "kind": kind, "state": state, "params": params.urlencode(),
    })
