"""Admin order stages and counts; delivered orders stay in the searchable archive."""

from django.contrib import admin
from django.db.models import Count, Q
from django.utils.translation import gettext_lazy as _

from .models import FulfillmentStatus as Status

STAGES = (
    (
        "active",
        _("Active orders"),
        (Status.NEW, Status.PROCESSING, Status.SHIPPED, Status.IN_TRANSIT),
    ),
    ("new", _("Not started"), (Status.NEW,)),
    ("processing", _("In preparation"), (Status.PROCESSING,)),
    ("shipped", _("Handed to delivery"), (Status.SHIPPED,)),
    ("in_transit", _("Out for delivery"), (Status.IN_TRANSIT,)),
    ("archive", _("Archive · delivered"), (Status.DELIVERED,)),
    ("cancelled", _("Cancelled"), (Status.CANCELLED,)),
    ("all", _("Total orders"), tuple(Status)),
)


def selected_stage(request):
    value = request.GET.get("stage")
    if value in {key for key, _, _ in STAGES}:
        return value
    # Existing dashboard and refund links must still show their requested records.
    if any(key.startswith("fulfillment_status") or key == "refund" for key in request.GET):
        return "all"
    return "active"


class OrderStageFilter(admin.SimpleListFilter):
    title = _("Order stage")
    parameter_name = "stage"

    def lookups(self, request, model_admin):
        return [(key, label) for key, label, _ in STAGES]

    def queryset(self, request, queryset):
        stage = selected_stage(request)
        statuses = next(statuses for key, _, statuses in STAGES if key == stage)
        return queryset.filter(fulfillment_status__in=statuses)


def stage_context(request, queryset):
    counts = queryset.aggregate(
        **{
            key: Count("pk", filter=Q(fulfillment_status__in=statuses))
            for key, _, statuses in STAGES
        }
    )
    rows = []
    for key, label, _statuses in STAGES:
        query = request.GET.copy()
        for field in list(query):
            if field in ("p", "stage", "refund") or field.startswith("fulfillment_status"):
                query.pop(field)
        query["stage"] = key
        rows.append(
            {
                "key": key,
                "label": label,
                "count": counts[key],
                "url": "?" + query.urlencode(),
                "active": key == selected_stage(request),
            }
        )
    return {"order_stages": rows, "order_stage": selected_stage(request)}
