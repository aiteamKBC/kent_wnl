"""Read-only queue filters: never create orders or change lead records."""
from django.contrib import admin
from django.db.models import Count
from django.utils.translation import get_language

LABELS = {
    "NEW": ("جديد", "New"),
    "INQUIRY": ("استفسار عميل", "Customer inquiry"),
    "CONTACTED": ("تم التواصل", "Contacted"),
    "PROPOSAL_SENT": ("تم إرسال العرض", "Proposal sent"),
    "NEEDS_AGREEMENT": ("محتاج اتفاق / عقد", "Needs agreement / contract"),
    "WON": ("تم الاتفاق", "Agreed"),
    "NEEDS_ORDER": ("محتاج فتح أوردر", "Needs order creation"),
    "PROCESSING": ("قيد التنفيذ", "In progress"),
    "AWAITING_DELIVERY": ("بانتظار التوصيل", "Awaiting delivery"),
    "DELIVERED": ("تم التوصيل", "Delivered"),
    "CANCELLED": ("ملغي", "Cancelled"),
    "LOST": ("لم يتم الاتفاق", "Not agreed"),
}
ARCHIVED = ("DELIVERED", "CANCELLED", "LOST")


def bilingual(ar, en):
    return ar if (get_language() or "ar").startswith("ar") else en


def stages():
    return [
        ("all", bilingual("الكل", "All"), tuple(LABELS)),
        ("active", bilingual("قيد المتابعة", "Active"), tuple(s for s in LABELS if s not in ARCHIVED)),
        *[(key, bilingual(*label), (key,)) for key, label in LABELS.items()],
        ("archive", bilingual("الأرشيف", "Archive"), ARCHIVED),
    ]


class QuoteStageFilter(admin.SimpleListFilter):
    title = "المتابعة / Workflow"
    parameter_name = "stage"

    def lookups(self, request, model_admin):
        self.title = bilingual("المتابعة", "Workflow")
        return [(key, label) for key, label, _ in stages()]

    def queryset(self, request, queryset):
        for key, _, statuses in stages():
            if key == self.value():
                return queryset.filter(status__in=statuses)
        return queryset


def stage_context(request, queryset):
    counts = dict(queryset.order_by().values_list("status").annotate(total=Count("pk")))
    rows = []
    selected = request.GET.get("stage", "all")
    for key, label, statuses in stages():
        query = request.GET.copy()
        for field in list(query):
            if field in ("p", "stage") or field.startswith("status"):
                query.pop(field)
        query["stage"] = key
        rows.append({"key": key, "label": label, "count": sum(counts.get(s, 0) for s in statuses),
                     "url": "?" + query.urlencode(), "active": key == selected})
    return {"quote_stages": rows, "quote_workflow_help": bilingual(
        "غيّري الحالة ثم اضغطي حفظ. الأرشيف يجمع ما تم توصيله والملغي وما لم يتم الاتفاق عليه، دون حذف. الأعداد تشمل كل الطلبات المسموح لك برؤيتها؛ البحث والمرشحات يضيّقان النتائج. «محتاج فتح أوردر» للمتابعة فقط ولا ينشئ طلب شراء تلقائيًا.",
        "Change the status, then press Save. Archive includes delivered, cancelled and not-agreed requests without deleting them. Counts cover all requests you may view; search and filters narrow the results. Needs order creation is a reminder and does not create a purchase order.",
    )}
