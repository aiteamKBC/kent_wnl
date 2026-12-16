"""Small per-admin event inbox; reading never changes an order or request's status."""
import json

from django.apps import apps
from django.db.models.signals import post_save, pre_save
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from .models import AdminEvent, AdminNotificationState
from .roles import is_admin_user

SOURCES = {
    "orders.Order": ("طلب شراء جديد", "New order", ("payment_status", "fulfillment_status")),
    "orders.PaymentAttempt": ("محاولة دفع جديدة", "New payment attempt", ("state",)),
    "leads.QuoteRequest": ("طلب تسعير جديد", "New quote request", ("status", "confidential")),
    "leads.ContactMessage": ("رسالة عميل جديدة", "New customer message", ("status",)),
    "reviews.Review": ("رأي عميل جديد", "New customer review", ("is_published", "reply")),
    "django_q.Task": ("مشكلة في مهمة بالنظام", "System task failed", ("success",)),
    "django_q.Failure": ("مشكلة في مهمة بالنظام", "System task failed", ("success",)),
}


def before_save(sender, instance, raw=False, **kwargs):
    if raw or not instance.pk:
        return
    fields = [f for f in SOURCES[sender._meta.label][2] if hasattr(instance, f)]
    instance._notification_before = sender.objects.filter(pk=instance.pk).values(*fields).first() if fields else {}


def after_save(sender, instance, created, raw=False, **kwargs):
    if raw:
        return
    source = sender._meta.label
    ar, en, fields = SOURCES[source]
    previous = getattr(instance, "_notification_before", None)
    changed = previous is not None and any(previous.get(f) != getattr(instance, f, None) for f in fields if f in previous)
    if not created and not changed:
        return
    if source.startswith("django_q.") and instance.success:
        return
    target = instance
    if source == "orders.PaymentAttempt":
        target = instance.order
    if not created:
        ar, en = "تحديث حالة: " + ar.replace(" جديد", ""), "Status update: " + en.replace("New ", "")
    if source == "orders.Order" and instance.payment_status == "FAILED":
        ar, en = "تعذر دفع طلب شراء", "Order payment failed"
    permission = f"{target._meta.app_label}.view_{target._meta.model_name}"
    model = target._meta.model_name
    if source.startswith("django_q."):
        model, permission = "failure", "django_q.view_failure"
    admin_only = bool(getattr(instance, "confidential", False))
    if source == "leads.QuoteRequest":
        AdminEvent.objects.filter(source=source, object_id=str(instance.pk)).update(admin_only=admin_only)
    AdminEvent.objects.create(source=source, object_id=str(instance.pk), label_ar=ar, label_en=en,
        permission=permission, admin_only=admin_only,
        url=reverse(f"admin:{target._meta.app_label}_{model}_change", args=[target.pk]))


def connect_notifications():
    for label in SOURCES:
        model = apps.get_model(label)
        pre_save.connect(before_save, sender=model, dispatch_uid="notification-before:" + label)
        post_save.connect(after_save, sender=model, dispatch_uid="notification-after:" + label)


def visible_events(user):
    permissions = set(user.get_all_permissions())
    events = AdminEvent.objects.all()
    if not user.is_superuser:
        events = events.filter(permission__in=permissions)
    if not is_admin_user(user):
        events = events.filter(admin_only=False)
    return events


@require_http_methods(["GET", "POST"])
def notification_inbox(request):
    events = visible_events(request.user)
    state, _ = AdminNotificationState.objects.get_or_create(user=request.user)
    if request.method == "POST":
        try:
            last_id = int(json.loads(request.body).get("through", 0))
        except (ValueError, TypeError, json.JSONDecodeError):
            return JsonResponse({"error": "Invalid cursor"}, status=400)
        last = events.filter(id__lte=last_id).values_list("id", flat=True).first() or 0
        AdminNotificationState.objects.filter(pk=state.pk, last_seen_id__lt=last).update(last_seen_id=last)
        state.refresh_from_db()
    rows = list(events[:30])
    ar = request.LANGUAGE_CODE.startswith("ar")
    response = JsonResponse({
        "unread": events.filter(id__gt=state.last_seen_id).count(),
        "through": rows[0].pk if rows else 0,
        "items": [{"id": e.pk, "label": e.label_ar if ar else e.label_en, "url": e.url,
                   "created_at": e.created_at.isoformat(), "unread": e.pk > state.last_seen_id} for e in rows],
    })
    response["Cache-Control"] = "no-store"
    return response
