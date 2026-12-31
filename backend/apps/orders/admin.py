from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse, Http404
from django.db import transaction
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse, path
from django.utils.html import format_html, format_html_join
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import action, display

from apps.core.roles import is_admin_user

from .admin_workflow import OrderStageFilter, stage_context
from .models import (
    FulfillmentStatus,
    Order,
    OrderItem,
    PaymentAttempt,
    PaymentMethod,
    PaymentStatus,
    ShippingZone,
)
from .services import confirm_refund, refunds_pending, release_stock, reserve_stock

PAYMENT_TONES = {
    PaymentStatus.PENDING.label: "warning",
    PaymentStatus.PAID.label: "success",
    PaymentStatus.FAILED.label: "danger",
    PaymentStatus.REFUNDED.label: "info",
}

# Fields the Sales group may change on an order (spec §10.2). Everything else is read-only.
SALES_EDITABLE = ("fulfillment_status", "internal_notes", "assigned_to")


def engraving_downloads(item):
    if not item.pk or not item.personalization.get('line1'):
        return 'لا يوجد تخصيص مسجّل'
    ready = bool(item.engraving_width_mm and item.engraving_height_mm)
    png = reverse('admin:orders_engraving_file', args=[item.order_id, item.pk, 'png']) + '?download=1'
    dxf = reverse('admin:orders_engraving_file', args=[item.order_id, item.pk, 'dxf'])
    if not ready:
        dxf += '?preview=1'
    dimensions = reverse('admin:orders_order_change', args=[item.order_id]) + '#items-group'
    from .nameplate_templates import selected_template, TEMPLATES
    key = selected_template(item.product, item.personalization) if item.product_id else None
    if key:
        template = TEMPLATES[key]
        full = format_html(
            '<div class="kent-engraving-actions"><a href="{}">PNG — النيم تاج كاملة</a>'
            '<a href="{}">DXF — النيم تاج كاملة</a></div><small>قالب {} · {} × {} مم. راجعي البروفة قبل التنفيذ.</small>',
            reverse('admin:orders_engraving_file', args=[item.order_id, item.pk, 'full-png']),
            reverse('admin:orders_engraving_file', args=[item.order_id, item.pk, 'full-dxf']),
            template['label'], template['width_mm'], template['height_mm'],
        )
    elif item.product_id:
        full = format_html('<small>اختاري قالب النيم تاج من إعدادات المنتج للتصميم الكامل.</small><a href="{}">اختيار القالب</a>', reverse('admin:catalog_product_change', args=[item.product_id]))
    else:
        full = ''
    return format_html(
        '<div class="kent-engraving-files"><div>{} · {}</div>'
        '{}<details><summary>ملفات النقش المنفصلة</summary>'
        '<div class="kent-engraving-actions"><a href="{}">تنزيل PNG</a>'
        '<a href="{}">{}</a></div><small>{}</small>'
        '<a href="{}">تحديد مقاس الحفر الفعلي</a></details></div>',
        item.personalization.get('line1', ''), item.personalization.get('line2', ''),
        full, png, dxf, 'تنزيل DXF' if ready else 'تنزيل DXF تجريبي',
        'ملفات نقش الاسم والوظيفة؛ راجعي البروفة قبل الحفر.' if ready else
        'للتجربة فقط: DXF بمقاس افتراضي ٢٠٠ × ٦٠ مم، وليس للتنفيذ. حددي مقاس الحفر الحقيقي واحفظي الطلب لتنزيل ملف التنفيذ.',
        dimensions,
    )


class RefundFilter(admin.SimpleListFilter):
    """Cancelled online orders whose money still has to go back, and those already refunded."""

    title = _("refund")
    parameter_name = "refund"

    def lookups(self, request, model_admin):
        return [("pending", _("Refund to send")), ("done", _("Refunded"))]

    def queryset(self, request, queryset):
        if self.value() == "pending":
            return queryset.filter(pk__in=refunds_pending().values("pk"))
        if self.value() == "done":
            return queryset.filter(payment_status=PaymentStatus.REFUNDED)
        return queryset


def new_orders_badge(request):
    """Sidebar badge: orders still NEW that need handling (COD, or Paymob once paid)."""
    count = Order.objects.filter(
        Q(payment_method=PaymentMethod.COD) | Q(payment_status=PaymentStatus.PAID),
        fulfillment_status=FulfillmentStatus.NEW,
    ).count()
    return count or None


class EngravingDimensionsForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = ['engraving_width_mm', 'engraving_height_mm']

    def clean(self):
        data = super().clean()
        if bool(data.get('engraving_width_mm')) != bool(data.get('engraving_height_mm')):
            raise forms.ValidationError('اكتبي عرض وارتفاع مساحة الحفر معًا، ثم احفظي الطلب.')
        return data


class OrderItemInline(TabularInline):
    model = OrderItem
    form = EngravingDimensionsForm
    fields = ["product", "crystal", "finish", "qty", "unit_price", "line_total_display", "personalization", "engraving_width_mm", "engraving_height_mm", "engraving_files"]
    readonly_fields = [field for field in fields if field not in ['engraving_width_mm', 'engraving_height_mm']]
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return is_admin_user(request.user) and request.user.has_perm('orders.change_order')

    def get_readonly_fields(self, request, obj=None):
        return self.readonly_fields if self.has_change_permission(request, obj) else self.fields

    @display(description='معاينة وملفات الحفر')
    def engraving_files(self, obj):
        if not obj.pk or not obj.personalization.get('line1'):
            return 'لا يوجد تخصيص مسجّل'
        png = reverse('admin:orders_engraving_file', args=[obj.order_id, obj.pk, 'png'])
        return format_html(
            '<div style="min-width:240px"><img src="{}" alt="معاينة النقش" style="width:240px;background:#eee;padding:8px"><br>'
            '{}</div>', png, engraving_downloads(obj),
        )

    @display(description=_("line total"))
    def line_total_display(self, obj):
        return obj.line_total


class PaymentAttemptInline(TabularInline):
    model = PaymentAttempt
    fields = readonly_fields = (
        "reference",
        "state",
        "amount_cents",
        "currency",
        "provider_order_id",
        "transaction_id",
        "created_at",
    )
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("orders.view_order")


@admin.register(Order)
class OrderAdmin(ModelAdmin):
    def get_urls(self):
        return [path('<int:order_id>/engraving/<int:item_id>/<str:kind>/', self.admin_site.admin_view(self.engraving_file), name='orders_engraving_file'), *super().get_urls()]

    def engraving_file(self, request, order_id, item_id, kind):
        from .engraving import png_proof, dxf_artwork
        from .nameplate_templates import selected_template, full_png, full_dxf
        order = self.get_object(request, str(order_id))
        if order is None: raise Http404
        if not self.has_view_permission(request, order): raise PermissionDenied
        item = order.items.filter(pk=item_id).first()
        if item is None or not item.personalization.get('line1') or kind not in ['png', 'dxf', 'full-png', 'full-dxf']:
            raise Http404
        if kind.startswith('full-'):
            key = selected_template(item.product, item.personalization) if item.product_id else None
            extension = kind.removeprefix('full-')
            try:
                data = (full_dxf if extension == 'dxf' else full_png)(key, item.personalization)
            except ValueError as error:
                return HttpResponse(str(error), status=400, content_type='text/plain; charset=utf-8')
            response = HttpResponse(data, content_type='application/dxf' if extension == 'dxf' else 'image/png')
            response['Content-Disposition'] = f'attachment; filename="{order.reference}-item-{item.pk}-{key}-full-nameplate.{extension}"'
            response['Cache-Control'] = 'private, no-store'
            return response
        width = float(item.engraving_width_mm or 0)
        height = float(item.engraving_height_mm or 0)
        preview = kind == 'dxf' and request.GET.get('preview') == '1' and not (width and height)
        if preview:
            width, height = 200, 60
        try:
            data = dxf_artwork(item.personalization, width, height) if kind == 'dxf' else png_proof(item.personalization, width or 200, height or 60)
        except ValueError as error:
            return HttpResponse(str(error), status=400, content_type='text/plain; charset=utf-8')
        response = HttpResponse(data, content_type='application/dxf' if kind == 'dxf' else 'image/png')
        disposition = 'attachment' if kind == 'dxf' or request.GET.get('download') else 'inline'
        suffix = '-PREVIEW-200x60mm-NOT-FOR-PRODUCTION' if preview else ''
        response['Content-Disposition'] = f'{disposition}; filename="{order.reference}-item-{item.pk}{suffix}.{kind}"'
        response['Cache-Control'] = 'private, no-store'
        return response

    list_before_template = "admin/orders/workflow.html"
    actions = ["start_preparation", "hand_to_delivery", "out_for_delivery", "confirm_delivery"]
    kent_head_title = _("Purchase orders")
    kent_head_subtitle = _("Review order details, payment and fulfillment.")
    kent_head_count_label = _("orders")
    inlines = [OrderItemInline, PaymentAttemptInline]

    def get_inlines(self, request, obj=None):
        return self.inlines if obj and obj.payment_attempts.exists() else [OrderItemInline]

    list_display = [
        "reference",
        "name",
        "phone",
        "items_summary",
        "engraving_files",
        "governorate",
        "total",
        "payment_method",
        "payment_badge",
        "fulfillment_status",
        "created_at",
    ]
    list_display_links = ["reference", "name"]
    list_editable = ["fulfillment_status"]
    list_filter = [
        OrderStageFilter,
        RefundFilter,
        "payment_method",
        "payment_status",
        "fulfillment_status",
        "created_at",
        "governorate",
        "assigned_to",
    ]
    search_fields = ["reference", "name", "phone", "email", "paymob_transaction_id"]
    date_hierarchy = "created_at"
    list_select_related = ["governorate", "assigned_to"]

    @display(description='ملفات النيم تاج والحفر')
    def engraving_files(self, obj):
        items = [item for item in obj.items.all() if item.personalization.get('line1')]
        if not items:
            return 'لا يوجد تخصيص مسجّل'
        return format_html_join('', '<div><strong>{}</strong>{}</div>', (
            (item.catalog_item.name, engraving_downloads(item)) for item in items
        ))

    fieldsets = [
        (
            _("Workflow"),
            {
                "fields": [
                    "reference",
                    "fulfillment_status",
                    "delivered_at",
                    "consumer_policy",
                    "assigned_to",
                    "internal_notes",
                    "created_at",
                ]
            },
        ),
        (
            _("Payment"),
            {
                "fields": [
                    "payment_method",
                    "payment_status",
                    "paid_at",
                    "subtotal",
                    "shipping_fee",
                    "total",
                    "currency",
                ]
            },
        ),
        (
            _("Cancellation & refund"),
            {"fields": ["cancelled_at", "cancel_fee", "refund_due_display", "refunded_at"]},
        ),
        (
            _("Customer & delivery"),
            {
                "fields": [
                    "name",
                    "phone",
                    "email",
                    "governorate",
                    "city",
                    "address_line1",
                    "address_line2",
                    "notes",
                    "language",
                ]
            },
        ),
        (
            _("Paymob"),
            {
                "classes": ["collapse"],
                "fields": ["paymob_intention_id", "paymob_order_id", "paymob_transaction_id"],
            },
        ),
        (_("Attribution"), {"classes": ["collapse"], "fields": ["utm"]}),
    ]
    all_fields = [f for _, opts in fieldsets for f in opts["fields"]]
    # Money, payment method and Paymob data are never edited by hand.
    admin_readonly_fields = [
        "consumer_policy",
        "reference",
        "created_at",
        "payment_method",
        "paid_at",
        "subtotal",
        "shipping_fee",
        "total",
        "currency",
        "governorate",
        "language",
        "paymob_intention_id",
        "paymob_order_id",
        "paymob_transaction_id",
        "utm",
        "cancelled_at",
        "cancel_fee",
        "refund_due_display",
        "refunded_at",
    ]
    actions_detail = ["confirm_refund_action"]

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("items__product", "items__crystal")

    class Media:
        css = {"all": ("admin/kent/kent-order-workflow.css",)}

    def changelist_view(self, request, extra_context=None):
        context = {**(extra_context or {}), **stage_context(request, self.get_queryset(request))}
        return super().changelist_view(request, extra_context=context)

    def _advance_selected(self, request, queryset, source, target):
        if not self.has_change_permission(request):
            from django.core.exceptions import PermissionDenied

            raise PermissionDenied
        changed = skipped = 0
        with transaction.atomic():
            for order in queryset.select_for_update(of=("self",)):
                eligible = (
                    order.payment_method == PaymentMethod.COD
                    or order.payment_status == PaymentStatus.PAID
                )
                if (
                    order.fulfillment_status not in source
                    or not eligible
                    or not self.has_change_permission(request, order)
                ):
                    skipped += 1
                    continue
                order.fulfillment_status = target
                order.save(update_fields=["fulfillment_status", "updated_at"])
                self.log_change(
                    request, order, [{"changed": {"fields": [str(_("fulfillment status"))]}}]
                )
                changed += 1
        self.message_user(
            request,
            _(
                "Updated %(changed)s orders; skipped %(skipped)s orders with an incompatible stage or unpaid online payment."
            )
            % {"changed": changed, "skipped": skipped},
            messages.SUCCESS if not skipped else messages.WARNING,
        )

    @admin.action(description=_("Start preparing selected orders"), permissions=["change"])
    def start_preparation(self, request, queryset):
        self._advance_selected(
            request, queryset, [FulfillmentStatus.NEW], FulfillmentStatus.PROCESSING
        )

    @admin.action(description=_("Hand selected orders to delivery"), permissions=["change"])
    def hand_to_delivery(self, request, queryset):
        self._advance_selected(
            request, queryset, [FulfillmentStatus.PROCESSING], FulfillmentStatus.SHIPPED
        )

    @admin.action(description=_("Mark selected orders out for delivery"), permissions=["change"])
    def out_for_delivery(self, request, queryset):
        self._advance_selected(
            request, queryset, [FulfillmentStatus.SHIPPED], FulfillmentStatus.IN_TRANSIT
        )

    @admin.action(description=_("Confirm delivery and move to archive"), permissions=["change"])
    def confirm_delivery(self, request, queryset):
        self._advance_selected(
            request,
            queryset,
            [FulfillmentStatus.SHIPPED, FulfillmentStatus.IN_TRANSIT],
            FulfillmentStatus.DELIVERED,
        )

    @display(description=_("items"))
    def items_summary(self, obj):
        separator = "، " if (get_language() or "").startswith("ar") else ", "
        return separator.join(f"{item.catalog_item.name} × {item.qty}" for item in obj.items.all())

    @display(description=_("payment status"), ordering="payment_status", label=PAYMENT_TONES)
    def payment_badge(self, obj):
        return obj.get_payment_status_display()

    @display(description=_("refund to send"))
    def refund_due_display(self, obj):
        due = obj.refund_due
        return f"{due:,.2f} EGP" if due is not None else "—"

    def has_confirm_refund_permission(self, request, object_id=None):
        return is_admin_user(request.user)

    @action(
        description=_("Confirm refund sent"),
        permissions=["confirm_refund"],
        icon="currency_exchange",
    )
    def confirm_refund_action(self, request, object_id):
        order = self.get_object(request, object_id)
        if order is not None and confirm_refund(order):
            messages.success(request, _("Refund recorded: the order is now marked refunded."))
        else:
            messages.info(request, _("No refund is due on this order."))
        return redirect(reverse("admin:orders_order_change", args=[object_id]))

    def save_model(self, request, obj, form, change):
        before = (
            Order.objects.filter(pk=obj.pk).values_list("fulfillment_status", flat=True).first()
            if change
            else None
        )
        super().save_model(request, obj, form, change)
        # Cancelling gives the items back to stock; reopening takes them again.
        if before != obj.fulfillment_status:
            if obj.fulfillment_status == FulfillmentStatus.CANCELLED:
                release_stock(obj)
            elif before == FulfillmentStatus.CANCELLED:
                reserve_stock(obj)

    def has_add_permission(self, request):
        return False  # orders come from the website checkout only

    def get_readonly_fields(self, request, obj=None):
        if is_admin_user(request.user):
            return self.admin_readonly_fields
        return [f for f in self.all_fields if f not in SALES_EDITABLE]

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "assigned_to":
            from django.contrib.auth import get_user_model

            kwargs["queryset"] = get_user_model().objects.filter(is_staff=True, is_active=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(ShippingZone)
class ShippingZoneAdmin(ModelAdmin):
    list_display = ["governorate", "fee_egp", "is_active"]
    list_editable = ["fee_egp", "is_active"]
    ordering_field = "order"
    hide_ordering_field = True
    search_fields = ["governorate_ar", "governorate_en"]
    list_filter = ["is_active"]
    fields = ["governorate_ar", "governorate_en", "fee_egp", "is_active"]


from .models import ConsumerPolicy, ReturnRequest

@admin.register(ConsumerPolicy)
class ConsumerPolicyAdmin(ModelAdmin):
    fields = ['days', 'inspection', 'body_ar', 'body_en']
    def has_add_permission(self, request):
        return super().has_add_permission(request) and not ConsumerPolicy.objects.exists()
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(ReturnRequest)
class ReturnRequestAdmin(ModelAdmin):
    list_display = ['id', 'order', 'kind', 'reason', 'status', 'created_at']
    list_filter = ['status', 'kind', 'reason']
    search_fields = ['order__reference', 'order__phone', 'order__name']
    readonly_fields = ['order', 'item', 'quantity', 'kind', 'reason', 'description', 'photo_preview', 'created_at', 'updated_at']
    fields = [*readonly_fields, 'status', 'customer_message', 'internal_notes']
    def has_add_permission(self, request):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
    @admin.display(description='صورة المشكلة')
    def photo_preview(self, obj):
        import base64
        if not obj.photo:
            return '—'
        return format_html('<img style="max-width:320px;max-height:320px" alt="صورة المشكلة" src="data:image/jpeg;base64,{}">', base64.b64encode(bytes(obj.photo)).decode())
