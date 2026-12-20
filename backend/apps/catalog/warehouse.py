"""Read-only stock overview of the existing catalogue; edits use model admin forms."""
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.template.response import TemplateResponse
from django.urls import reverse
from django.views.decorators.http import require_GET

from .models import CrystalProduct, Product

LOW_STOCK = 3


@require_GET
def warehouse(request):
    if not request.user.has_perm("catalog.view_pricestock"):
        raise PermissionDenied
    # Include drafts and products in hidden collections, just like Prices & stock.
    products = Product.objects.select_related("collection", "product_type").prefetch_related("images")
    crystals = CrystalProduct.objects.all() if request.user.has_perm("catalog.view_crystalproduct") else CrystalProduct.objects.none()
    q = request.GET.get("q", "").strip()
    kind = request.GET.get("kind", "")
    state = request.GET.get("state", "")
    visibility = request.GET.get("visibility", "")
    if q:
        products = products.filter(Q(name_ar__icontains=q) | Q(name_en__icontains=q) | Q(code__icontains=q) | Q(slug__icontains=q) | Q(collection__name_ar__icontains=q) | Q(collection__name_en__icontains=q))
        crystals = crystals.filter(Q(name_ar__icontains=q) | Q(name_en__icontains=q) | Q(slug__icontains=q))
    if kind == "set":
        products, crystals = products.filter(is_full_set=True), crystals.none()
    elif kind == "piece":
        products, crystals = products.filter(is_full_set=False), crystals.none()
    elif kind == "crystal":
        products = products.none()
    if visibility in ("active", "hidden"):
        products = products.filter(is_active=visibility == "active")
        crystals = crystals.filter(is_active=visibility == "active")
    stock_filters = {
        "available": Q(track_stock=True, stock_quantity__gt=LOW_STOCK),
        "low": Q(track_stock=True, stock_quantity__gt=0, stock_quantity__lte=LOW_STOCK),
        "out": Q(track_stock=True, stock_quantity=0),
        "untracked": Q(track_stock=False),
    }
    if state in stock_filters:
        products, crystals = products.filter(stock_filters[state]), crystals.filter(stock_filters[state])
    # The same filtered collection drives both the summary and the paginated rows.
    entries = [("set" if obj.is_full_set else "piece", obj) for obj in products]
    entries.extend(("crystal", obj) for obj in crystals)
    entries.sort(key=lambda pair: (pair[0], pair[1].order, pair[1].pk))
    summary = {"total": len(entries), "tracked": 0, "low": 0, "out": 0, "untracked": 0}
    for _, obj in entries:
        if not obj.track_stock:
            summary["untracked"] += 1
        else:
            summary["tracked"] += 1
            summary["out"] += obj.stock_quantity == 0
            summary["low"] += 0 < obj.stock_quantity <= LOW_STOCK
    page = Paginator(entries, 40).get_page(request.GET.get("page"))
    # Import lazily: admin registers models before this view is used.
    from .admin import primary_image_url
    rows = []
    for item_kind, obj in page:
        model = {"set": "deskset", "piece": "piece", "crystal": "crystalproduct"}[item_kind]
        can_open = request.user.has_perm(f"catalog.view_{model}") or request.user.has_perm(f"catalog.change_{model}")
        rows.append({
            "name": obj.name_ar or obj.name_en, "kind": item_kind,
            "code": obj.slug if item_kind == "crystal" else obj.code or obj.slug,
            "collection": obj.get_color_display() if item_kind == "crystal" else obj.collection.name,
            "image": (obj.cover.url if obj.cover else "") if item_kind == "crystal" else primary_image_url(obj),
            "tracked": obj.track_stock, "quantity": obj.stock_quantity,
            "state": "untracked" if not obj.track_stock else "out" if obj.stock_quantity == 0 else "low" if obj.stock_quantity <= LOW_STOCK else "available",
            "price": obj.price if item_kind == "crystal" else obj.price_egp,
            "show_price": obj.show_price, "active": obj.is_active,
            "updated": obj.updated_at,
            "url": reverse(f"admin:catalog_{model}_change", args=[obj.pk]) if can_open else "",
        })
    params = request.GET.copy()
    params.pop("page", None)
    context = {**admin.site.each_context(request), "title": "المخزن", "rows": rows,
               "summary": summary, "page_obj": page, "querystring": params.urlencode(),
               "q": q, "kind": kind, "state": state, "visibility": visibility,
               "can_view_crystal": request.user.has_perm("catalog.view_crystalproduct"),
               "low_stock": LOW_STOCK}
    return TemplateResponse(request, "admin/catalog/warehouse.html", context)
