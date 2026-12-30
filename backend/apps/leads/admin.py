import csv

from django.contrib import admin
from django.http import HttpResponse, Http404
from django.core.exceptions import PermissionDenied
from django.urls import reverse, path
from django.utils import timezone
from django.utils.html import format_html, format_html_join
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import action

from apps.core.roles import is_admin_user

from .models import ContactMessage, LeadStatus, QuoteAttachment, QuoteRequest
from .admin_workflow import LABELS, QuoteStageFilter, bilingual, stage_context

# Fields the Sales group may change (spec §10.2). Everything else is read-only for them.
SALES_EDITABLE = ("status", "internal_notes", "assigned_to")


def new_quotes_badge(request):
    """Sidebar badge: how many quote requests are still NEW."""
    quotes = QuoteRequest.objects.filter(status=LeadStatus.NEW)
    if not is_admin_user(request.user):
        quotes = quotes.filter(confidential=False)
    count = quotes.count()
    return count or None


def csv_safe(value) -> str:
    """Neutralise spreadsheet formulas while keeping phone numbers like +2010… readable."""
    text = "" if value is None else str(value)
    if text[:1] in ("=", "@", "\t", "\r", "\n") or (
        text[:1] in ("+", "-") and not text[1:].isdigit()
    ):
        return "'" + text
    return text


def csv_response(filename: str, header: list[str], rows) -> HttpResponse:
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("﻿")  # BOM so Excel opens Arabic text correctly
    writer = csv.writer(response)
    writer.writerow(header)
    for row in rows:
        writer.writerow([csv_safe(v) for v in row])
    return response


def new_contacts_badge(request):
    """Sidebar badge: how many contact messages are still NEW."""
    return ContactMessage.objects.filter(status=LeadStatus.NEW).count() or None


class LeadAdminMixin:
    """Shared rules for every lead type: no manual creation, Sales edits workflow only."""

    def has_add_permission(self, request):
        return False

    def get_readonly_fields(self, request, obj=None):
        if is_admin_user(request.user):
            return self.admin_readonly_fields
        return [f for f in self.all_fields if f not in SALES_EDITABLE]

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "assigned_to":
            from django.contrib.auth import get_user_model

            kwargs["queryset"] = get_user_model().objects.filter(is_staff=True, is_active=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class QuoteAttachmentInline(admin.TabularInline):
    model = QuoteAttachment
    fields = ["original_name", "download"]
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("leads.view_quoterequest") and (
            obj is None or not obj.confidential or is_admin_user(request.user)
        )

    def has_change_permission(self, request, obj=None):
        return False

    @admin.display(description=_("Download"))
    def download(self, obj):
        return format_html(
            '<a href="{}">{}</a>',
            reverse("leads:attachment-download", args=[obj.pk]),
            _("Download private file"),
        )


@admin.register(QuoteRequest)
class QuoteRequestAdmin(LeadAdminMixin, ModelAdmin):
    @admin.display(description='نوع الطلب')
    def request_purpose(self, obj):
        if obj.request_details.get('intent') == 'purchase':
            return 'طلب شراء بالتخصيص' if obj.request_kind == 'personalization' else 'طلب شراء — تأكيد السعر'
        return obj.get_request_kind_display()

    @admin.display(description='تفاصيل التخصيص')
    def customization_summary(self, obj):
        details = obj.request_details or {}
        checkout = details.get('checkout') or {}
        if obj.request_kind != 'personalization' and not checkout:
            return details.get('item_name') or '—'
        colors = {'gold': 'ذهبي', 'silver': 'فضي', 'black': 'أسود'}
        rows = [
            ('الطلب', self.request_purpose(obj)),
            ('الاسم', details.get('line1', '')),
            ('الوظيفة', details.get('line2', '')),
            ('الخط', details.get('style_name') or details.get('style', '')),
            ('لون النقش', colors.get(details.get('engraving'), details.get('engraving', ''))),
            ('لون اللوحة', {'gold': 'ذهبي', 'silver': 'فضي', 'original': 'الأصلي'}.get(details.get('plate_color'), 'الأصلي')),
            ('حجم الخط', str(details.get('font_scale', 1)) + ' ×'),
            ('الزخرفة', details.get('ornament', 'none')),
            ('لوحة الاسم', details.get('nameplate_product', '')),
            ('الملاحظات', details.get('notes', '')),
        ]
        if obj.request_kind != 'personalization':
            rows = [('الطلب', self.request_purpose(obj)), ('المنتج', details.get('item_name') or obj.product or '—')]
        if checkout:
            rows += [
                ('طريقة الدفع المختارة', 'أونلاين عبر Paymob' if checkout.get('payment_method') == 'PAYMOB' else 'الدفع عند الاستلام'),
                ('حالة الدفع', 'بانتظار تأكيد السعر — لم يتم تحصيل مبلغ'),
                ('المحافظة', checkout.get('governorate_name', '')),
                ('المدينة', checkout.get('city', '')),
                ('العنوان', checkout.get('address_line1', '')),
                ('تفاصيل العنوان', checkout.get('address_line2', '')),
                ('ملاحظات التوصيل', checkout.get('notes', '')),
            ]
        return format_html('<dl>{}</dl>', format_html_join('', '<dt><strong>{}</strong></dt><dd>{}</dd>', rows))

    def get_urls(self):
        return [path('<int:object_id>/engraving/<str:kind>/', self.admin_site.admin_view(self.engraving_file), name='leads_engraving_file'), *super().get_urls()]

    def engraving_file(self, request, object_id, kind):
        from apps.orders.engraving import png_proof, dxf_artwork
        from apps.orders.nameplate_templates import full_png, full_dxf, quote_logos, selected_template
        obj = self.get_object(request, str(object_id))
        if obj is None: raise Http404
        if not self.has_view_permission(request, obj): raise PermissionDenied
        details = obj.request_details
        if obj.request_kind != 'personalization' or not details.get('line1') or kind not in ['png', 'dxf', 'full-png', 'full-dxf']:
            raise Http404
        if kind.startswith('full-'):
            key = selected_template(obj.product, details)
            extension = kind.removeprefix('full-')
            try:
                data = (full_dxf if extension == 'dxf' else full_png)(key, details, quote_logos(obj))
            except ValueError as error:
                return HttpResponse(str(error), status=400, content_type='text/plain; charset=utf-8')
            response = HttpResponse(data, content_type='application/dxf' if extension == 'dxf' else 'image/png')
            response['Content-Disposition'] = f'attachment; filename="{obj.reference}-{key}-full-nameplate.{extension}"'
            response['Cache-Control'] = 'private, no-store'
            return response
        width, height = float(obj.engraving_width_mm or 0), float(obj.engraving_height_mm or 0)
        preview = kind == 'dxf' and request.GET.get('preview') == '1' and not (width and height)
        if preview:
            width, height = 200, 60
        try:
            data = dxf_artwork(details, width, height) if kind == 'dxf' else png_proof(details, width or 200, height or 60)
        except ValueError as error:
            return HttpResponse(str(error), status=400, content_type='text/plain; charset=utf-8')
        response = HttpResponse(data, content_type='application/dxf' if kind == 'dxf' else 'image/png')
        suffix = '-PREVIEW-200x60mm-NOT-FOR-PRODUCTION' if preview else ''
        response['Content-Disposition'] = f'attachment; filename="{obj.reference}-engraving{suffix}.{kind}"'
        response['Cache-Control'] = 'private, no-store'
        return response

    @admin.display(description='ملفات النيم تاج والحفر')
    def engraving_files(self, obj):
        if not obj or obj.request_kind != 'personalization' or not obj.request_details.get('line1'):
            return '—'
        ready = bool(obj.engraving_width_mm and obj.engraving_height_mm)
        png_url = reverse('admin:leads_engraving_file', args=[obj.pk, 'png'])
        dxf_url = reverse('admin:leads_engraving_file', args=[obj.pk, 'dxf'])
        if not ready:
            dxf_url += '?preview=1'
        dimensions_url = reverse('admin:leads_quoterequest_change', args=[obj.pk]) + '#id_engraving_width_mm'
        has_preview = bool(obj.personalization_preview) or any(
            attachment.original_name == 'nameplate-preview.png' for attachment in obj.attachments.all()
        )
        full_preview = format_html(
            '<a href="{}">تنزيل PNG — صورة الطقم المخصصة</a>',
            reverse('leads:preview-download', args=[obj.pk]),
        ) if has_preview else ''
        from apps.orders.nameplate_templates import selected_template, TEMPLATES
        key = selected_template(obj.product, obj.request_details)
        if key:
            template = TEMPLATES[key]
            full_design = format_html(
                '<div class="kent-engraving-actions"><a href="{}">PNG — النيم تاج كاملة</a>'
                '<a href="{}">DXF — النيم تاج كاملة</a></div><small>قالب {} · {} × {} مم. الحدود والزخارف والاسم والوظيفة والشعار. راجعي البروفة قبل التنفيذ.</small>',
                reverse('admin:leads_engraving_file', args=[obj.pk, 'full-png']),
                reverse('admin:leads_engraving_file', args=[obj.pk, 'full-dxf']),
                template['label'], template['width_mm'], template['height_mm'],
            )
        elif obj.product_id:
            full_design = format_html('<small>التصميم الكامل يحتاج ربط قالب النيم تاج بهذا الطقم.</small><a href="{}">اختيار قالب النيم تاج</a>', reverse('admin:catalog_product_change', args=[obj.product_id]))
        else:
            full_design = ''
        return format_html(
            '<div class="kent-engraving-files">{}<details><summary>صورة الطقم وملفات النقش المنفصلة</summary><div class="kent-engraving-actions">'
            '{}<a href="{}" aria-label="تنزيل PNG للنقش فقط للطلب {}">PNG — النقش فقط</a>'
            '<a href="{}" aria-label="{} للطلب {}">{}</a></div>'
            '<small>{}</small><a href="{}">تحديد مقاس الحفر الفعلي</a></details></div>',
            full_design, full_preview, png_url, obj.reference, dxf_url,
            'تنزيل DXF' if ready else 'تنزيل DXF تجريبي', obj.reference,
            'تنزيل DXF' if ready else 'تنزيل DXF تجريبي',
            'ملفات نقش الاسم والوظيفة؛ راجعي البروفة قبل الحفر.' if ready else
            'للتجربة فقط: DXF بمقاس افتراضي ٢٠٠ × ٦٠ مم، وليس للتنفيذ. حددي مقاس الحفر الحقيقي واحفظي الطلب لتنزيل ملف التنفيذ.',
            dimensions_url,
        )

    inlines = [QuoteAttachmentInline]
    list_before_template = "admin/leads/workflow.html"

    class Media:
        css = {"all": ("admin/kent/kent-order-workflow.css",)}

    def changelist_view(self, request, extra_context=None):
        context = {**(extra_context or {}), **stage_context(request, self.get_queryset(request))}
        return super().changelist_view(request, extra_context=context)

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "status":
            kwargs["choices"] = [(key, bilingual(*label)) for key, label in LABELS.items()]
        return super().formfield_for_choice_field(db_field, request, **kwargs)

    def get_inlines(self, request, obj=None):
        return self.inlines if obj and obj.attachments.exists() else []

    def get_queryset(self, request):
        queryset = super().get_queryset(request).prefetch_related('attachments')
        return queryset if is_admin_user(request.user) else queryset.filter(confidential=False)

    list_display = [
        "reference",
        "name",
        "organization",
        "country",
        "product",
        "request_purpose",
        "engraving_files",
        "status",
        "assigned_to",
        "created_at",
    ]
    list_display_links = ["reference", "name"]
    list_editable = ["status"]  # changeable inline (spec §10.1)
    list_filter = [QuoteStageFilter, "request_kind", "country", "created_at", "language", "assigned_to"]
    search_fields = ["reference", "name", "phone", "email", "organization"]
    date_hierarchy = "created_at"
    list_select_related = ["product", "assigned_to"]
    actions = ["export_csv"]
    fieldsets = [
        (
            _("Workflow"),
            {"fields": ["reference", "status", "assigned_to", "internal_notes", "created_at"]},
        ),
        (
            _("Customer"),
            {"fields": ["name", "phone", "email", "organization", "country", "language"]},
        ),
        (
            _("Request"),
            {
                "fields": [
                    "product",
                    "collection",
                    "finish",
                    "quantity",
                    "message",
                    "personalization",
                    "customization_summary",
                    "personalization_preview_download",
                    "request_kind",
                    "request_details",
                    "engraving_width_mm",
                    "engraving_height_mm",
                    "engraving_files",
                    "confidential",
                ]
            },
        ),
        (_("Attribution"), {"classes": ["collapse"], "fields": ["page_url", "utm"]}),
    ]
    all_fields = [f for _, opts in fieldsets for f in opts["fields"]]
    admin_readonly_fields = ["reference", "created_at", "language", "page_url", "utm", "personalization_preview_download", "engraving_files", "customization_summary"]

    @admin.display(description=_("personalization preview"))
    def personalization_preview_download(self, obj):
        if not obj or not (obj.personalization_preview or any(
            attachment.original_name == 'nameplate-preview.png' for attachment in obj.attachments.all()
        )):
            return "—"
        return format_html(
            '<a href="{}">{}</a>',
            reverse("leads:preview-download", args=[obj.pk]),
            'تنزيل PNG — النيم تاج كاملة',
        )

    @action(description=_("Export selected to CSV"), permissions=["view"])
    def export_csv(self, request, queryset):
        header = [
            "reference",
            "created_at",
            "status",
            "name",
            "phone",
            "email",
            "organization",
            "country",
            "quantity",
            "product",
            "collection",
            "finish",
            "message",
            "language",
            "page_url",
            "utm",
            "assigned_to",
        ]
        rows = (
            [
                q.reference,
                timezone.localtime(q.created_at).strftime("%Y-%m-%d %H:%M"),
                q.get_status_display(),
                q.name,
                q.phone,
                q.email,
                q.organization,
                q.country,
                q.quantity,
                q.product.slug if q.product else "",
                q.collection.slug if q.collection else "",
                q.finish.slug if q.finish else "",
                q.message,
                q.language,
                q.page_url,
                "; ".join(f"{k}={v}" for k, v in q.utm.items()),
                q.assigned_to.get_username() if q.assigned_to else "",
            ]
            for q in queryset.select_related("product", "collection", "finish", "assigned_to")
        )
        stamp = timezone.localdate().isoformat()
        return csv_response(f"quote-requests-{stamp}.csv", header, rows)


@admin.register(ContactMessage)
class ContactMessageAdmin(LeadAdminMixin, ModelAdmin):
    list_display = ["name", "subject", "email", "phone", "status", "created_at"]
    list_display_links = ["name"]
    list_editable = ["status"]
    list_filter = ["status", "subject", "created_at", "language"]
    search_fields = ["name", "phone", "email", "message"]
    date_hierarchy = "created_at"
    actions = ["export_csv"]
    fieldsets = [
        (_("Workflow"), {"fields": ["status", "internal_notes", "created_at"]}),
        (
            _("Message"),
            {"fields": ["name", "phone", "email", "subject", "message", "language"]},
        ),
        (_("Attribution"), {"classes": ["collapse"], "fields": ["utm"]}),
    ]
    all_fields = [f for _, opts in fieldsets for f in opts["fields"]]
    admin_readonly_fields = ["created_at", "language", "utm"]

    @action(description=_("Export selected to CSV"), permissions=["view"])
    def export_csv(self, request, queryset):
        header = [
            "created_at",
            "status",
            "subject",
            "name",
            "phone",
            "email",
            "message",
            "language",
            "utm",
        ]
        rows = (
            [
                timezone.localtime(m.created_at).strftime("%Y-%m-%d %H:%M"),
                m.get_status_display(),
                m.subject,
                m.name,
                m.phone,
                m.email,
                m.message,
                m.language,
                "; ".join(f"{k}={v}" for k, v in m.utm.items()),
            ]
            for m in queryset
        )
        stamp = timezone.localdate().isoformat()
        return csv_response(f"contact-messages-{stamp}.csv", header, rows)
