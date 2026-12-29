from django.conf import settings
from django.contrib import admin, messages
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group, User
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from solo.admin import SingletonModelAdmin
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.forms.widgets import WysiwygWidget
from unfold.decorators import action, display
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .models import (
    Catalogue,
    CataloguePage,
    CataloguePhoto,
    HomePage,
    HomeSection,
    HomeSectionItem,
    MediaSlot,
    Page,
    SiteSettings,
    TrustStat,
)


class HomeSectionItemInline(TabularInline):
    model = HomeSectionItem
    extra = 0
    fields = [
        "title_ar",
        "title_en",
        "body_ar",
        "body_en",
        "image",
        "video",
        "url",
        "group",
        "is_visible",
        "order",
    ]


@admin.register(HomeSection)
class HomeSectionAdmin(ModelAdmin):
    list_before_template = "admin/kent/page_head.html"
    kent_head_title = _("Home page sections")
    kent_head_subtitle = _("Order the sections and control where they appear on the site.")
    kent_head_count_label = _("sections")
    kent_head_add_url = "admin:core_homesection_add"
    kent_head_add_label = _("Add a section")
    list_display = ["section_label", "title", "is_visible", "order"]
    list_editable = ["title", "is_visible"]
    ordering_field = "order"
    inlines = [HomeSectionItemInline]
    filter_horizontal = ["products"]
    fieldsets = [
        (
            _("Section"),
            {
                "fields": ["key", "is_visible", "order"],
                "description": _(
                    "Empty fields keep the design defaults. Items replace the default links, service cards, categories, materials or FAQ for this section. Product selections override automatic featured products; product ordering follows the catalog. Hero: each item is a slide (an image, a video, or both); the slides rotate in item order."
                ),
            },
        ),
        (
            _("Arabic"),
            {
                "fields": [
                    "title_ar",
                    "subtitle_ar",
                    "eyebrow_ar",
                    "button_text_ar",
                    "secondary_text_ar",
                ]
            },
        ),
        (
            _("English"),
            {
                "fields": [
                    "title_en",
                    "subtitle_en",
                    "eyebrow_en",
                    "button_text_en",
                    "secondary_text_en",
                ]
            },
        ),
        (_("Images & links"), {"fields": ["image", "button_url", "secondary_url", "products"]}),
    ]

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if obj and obj.key in ("navigation", "footer"):
            rest = [
                (name, {**opts, "fields": [f for f in opts["fields"] if f != "image"]})
                for name, opts in fieldsets[1:]
            ]
            logo = (
                "شعار الموقع — Kent Fine Touch",
                {"fields": ["client_logo_status", "image"],
                 "description": "هذا الشعار يخص الصفحة الرئيسية وكل صفحات العميل، وليس شعار لوحة الإدارة."},
            )
            return [fieldsets[0], logo, *rest]
        if not obj or obj.key != "hero":
            return fieldsets
        # Hero: the background media gets its own box, right under the section switches.
        rest = [
            (name, {**opts, "fields": [f for f in opts["fields"] if f != "image"]})
            for name, opts in fieldsets[1:]
        ]
        media = (
            _("Background photo or video"),
            {
                "fields": ["media_preview", "image", "video"],
                "description": _(
                    "Upload a photo to replace the hero picture, or a video to play instead "
                    "of it (the photo then shows while the video loads). Clear the video to go "
                    "back to the photo. For several rotating photos/videos, add items below."
                ),
            },
        )
        return [fieldsets[0], media, *rest]

    def get_readonly_fields(self, request, obj=None):
        return ["key", "media_preview", "client_logo_status"] if obj else []

    @display(description=_("Section"), ordering="key")
    def section_label(self, obj):
        return {
            "navigation": "الهيدر — القائمة وشعار الموقع",
            "footer": "الفوتر — الروابط وشعار الموقع",
        }.get(obj.key, obj.get_key_display())

    @display(description="الشعار المستخدم حاليًا")
    def client_logo_status(self, obj):
        if obj.image:
            return format_html(
                '<strong>Kent Fine Touch — شعار مخصص</strong><br>'
                '<img src="{}" alt="Kent Fine Touch" style="max-width:240px;max-height:100px;object-fit:contain">',
                obj.image.url,
            )
        return (
            "Kent Fine Touch — الشعار الافتراضي المعتمد. "
            + ("نسختان حسب الوضع الفاتح والداكن." if obj.key == "navigation"
               else "النسخة الفاتحة على خلفية الفوتر الداكنة في الوضعين.")
        )

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if obj and obj.key in ("navigation", "footer") and "image" in form.base_fields:
            image = form.base_fields["image"]
            image.label = ("شعار الموقع في أعلى الصفحات (الهيدر)" if obj.key == "navigation"
                           else "شعار الموقع في أسفل الصفحات (الفوتر)")
            image.help_text = (
                "استبدال شعار Kent Fine Touch في كل صفحات العميل. "
                "اتركي الحقل فارغًا للاحتفاظ بالشعار الافتراضي المعتمد. "
                "الصورة المرفوعة تُستخدم في الوضعين الفاتح والداكن."
            )
        return form

    @display(description=_("Now on the site"))
    def media_preview(self, obj):
        if obj.video:
            return format_html(
                '<video src="{}" poster="{}" muted loop autoplay playsinline '
                'style="max-width:420px;border-radius:8px"></video>',
                obj.video.url,
                obj.image.url if obj.image else "",
            )
        if obj.image:
            return format_html(
                '<img src="{}" alt="" style="max-width:420px;border-radius:8px">', obj.image.url
            )
        return _("The design's default photo (nothing uploaded yet).")

    def has_delete_permission(self, request, obj=None):
        return False

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if db_field.name == "products":
            from apps.catalog.models import Product

            object_id = request.resolver_match.kwargs.get("object_id")
            section = HomeSection.objects.filter(pk=object_id).first() if object_id else None
            if section and section.key in ("sets", "promos", "pieces"):
                kwargs["queryset"] = Product.objects.filter(is_full_set=section.key != "pieces")
        return super().formfield_for_manytomany(db_field, request, **kwargs)


# --------------------------------------------------------------------------- users & groups

admin.site.unregister(User)
admin.site.unregister(Group)


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm
    list_display = ["username", "email", "first_name", "last_name", "role", "is_active"]

    @display(description=_("role"))
    def role(self, obj):
        if obj.is_superuser:
            return _("Superuser")
        return ", ".join(g.name for g in obj.groups.all()) or "—"


@admin.register(Group)
class GroupAdmin(BaseGroupAdmin, ModelAdmin):
    pass


# --------------------------------------------------------------------------- content


@admin.register(HomePage)
class HomePageAdmin(SingletonModelAdmin, ModelAdmin):
    """Everything the home page shows. The order of the sets = drag order in Catalog → Sets."""

    readonly_fields = ["sets_order_hint"]
    fieldsets = [
        (
            _("Heading"),
            {"fields": [("title_ar", "title_en"), ("subtitle_ar", "subtitle_en")]},
        ),
        (
            _("Set grid"),
            {"fields": [("show_filters", "sets_per_page"), "sets_order_hint"]},
        ),
        (
            _("Corporate banner"),
            {
                "fields": [
                    "show_corporate",
                    ("corporate_title_ar", "corporate_title_en"),
                    ("corporate_button_ar", "corporate_button_en"),
                    "corporate_image",
                ]
            },
        ),
    ]

    @display(description=_("Order of the sets"))
    def sets_order_hint(self, obj):
        return format_html(
            '{} <a class="kent-link" href="{}">{}</a>. {} <a class="kent-link" href="{}">{}</a>.',
            _("Drag the sets into place in"),
            reverse("admin:catalog_deskset_changelist"),
            _("Catalog → Sets"),
            _("Prices, purchase and stock are in"),
            reverse("admin:catalog_pricestock_changelist"),
            _("Prices & stock"),
        )


@admin.register(SiteSettings)
class SiteSettingsAdmin(SingletonModelAdmin, ModelAdmin):
    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if getattr(request, "LANGUAGE_CODE", "ar").startswith("en"):
            return [("Product buttons", {**fieldsets[0][1], "description": "Switches save automatically. Sets, pieces and crystals are independent. Personalization is available only for supported products."}), *fieldsets[1:]]
        return fieldsets

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if getattr(request, "LANGUAGE_CODE", "ar").startswith("en"):
            groups = {"sets": "Sets", "pieces": "Pieces", "crystals": "Crystals"}
            actions = {"model_3d": "Show 3D", "buy": "Buy now", "cart": "Add to cart", "personalize": "Personalize"}
            for group, label in groups.items():
                for action, title in actions.items():
                    field = form.base_fields.get(f"{group}_show_{action}")
                    if field is not None:
                        field.label = f"{label} — {title}"
        return form

    class Media:
        js = ["admin/kent/product-action-switches.js"]

    def get_urls(self):
        return [path("product-actions/", self.admin_site.admin_view(self.save_product_action), name="core_sitesettings_product_actions")] + super().get_urls()

    def save_product_action(self, request):
        if request.method != "POST":
            return JsonResponse({"error": "POST required"}, status=405)
        site = SiteSettings.get_solo()
        if not self.has_change_permission(request, site):
            return JsonResponse({"error": "Permission denied"}, status=403)
        field = request.POST.get("field", "")
        allowed = {f.name for f in SiteSettings._meta.fields if f.name.startswith(("sets_show_", "pieces_show_", "crystals_show_"))}
        value = request.POST.get("value")
        if field not in allowed or value not in ("true", "false"):
            return JsonResponse({"error": "Invalid switch"}, status=400)
        setattr(site, field, value == "true")
        site.save(update_fields=[field])
        return JsonResponse({"field": field, "value": getattr(site, field)})

    fieldsets = [
        ("أزرار المنتجات", {"classes": ["tab"], "description": "تحكم في إظهار الأزرار حسب القسم. الإخفاء لا يحذف المنتجات أو يغيّر المخزون أو صلاحية الشراء. التخصيص يظهر فقط للأصناف التي تدعمه. تُحفظ المفاتيح تلقائيًا. انتظري رسالة تم الحفظ.", "fields": [
            ('sets_show_model_3d', 'sets_show_buy', 'sets_show_cart', 'sets_show_personalize'),
            ('pieces_show_model_3d', 'pieces_show_buy', 'pieces_show_cart', 'pieces_show_personalize'),
            ('crystals_show_model_3d', 'crystals_show_buy', 'crystals_show_cart'),
        ]}),
        (
            _("Company"),
            {
                "classes": ["tab"],
                "fields": [
                    "company_name_ar",
                    "company_name_en",
                    "founded_year",
                    "default_og_image",
                ],
            },
        ),
        (
            _("Contact"),
            {
                "classes": ["tab"],
                "fields": [
                    "phone",
                    "whatsapp",
                    "public_email",
                    "sales_email",
                    "address_ar",
                    "address_en",
                    "hours_ar",
                    "hours_en",
                    "map_embed_url",
                ],
            },
        ),
        (
            _("Social"),
            {"classes": ["tab"], "fields": ["facebook_url", "instagram_url", "linkedin_url"]},
        ),
        (
            _("Shipping & pricing"),
            {
                "classes": ["tab"],
                "fields": [
                    "free_shipping_threshold",
                    "personalization_fee_egp",
                    "cancel_free_hours",
                    "cancel_fee_percent",
                ],
            },
        ),
        (
            _("Announcement bar"),
            {
                "classes": ["tab"],
                "fields": [
                    "announcement_active",
                    "announcement_text",
                    "announcement_url",
                    ("announcement_bg", "announcement_fg"),
                ],
                "description": _(
                    "A coloured strip at the top of every page. "
                    "Use it for promotions, free shipping notices or seasonal offers."
                ),
            },
        ),
    ]


@admin.register(TrustStat)
class TrustStatAdmin(ModelAdmin):
    list_before_template = "admin/kent/page_head.html"
    kent_head_title = _("Trust stats")
    kent_head_subtitle = _("Manage the numbers, labels and the order they appear on the site.")
    kent_head_count_label = _("stats")
    kent_head_add_url = "admin:core_truststat_add"
    kent_head_add_label = _("Add a stat")
    list_display = ["label", "value", "placeholder_flag", "edit_button"]
    list_display_links = None
    list_editable = ["label", "value"]
    ordering_field = "order"
    hide_ordering_field = True
    fields = ["value", "label_ar", "label_en"]

    @display(description="")
    def edit_button(self, obj):
        url = reverse("admin:core_truststat_change", args=[obj.pk])
        return format_html(
            '<a class="kent-card-edit-ico" href="{}" title="{}">'
            '<span class="material-symbols-outlined" aria-hidden="true">tune</span></a>',
            url,
            _("All fields (incl. English)"),
        )

    @display(description="")
    def placeholder_flag(self, obj):
        v = (obj.value or "").strip()
        if v.startswith("[") and v.endswith("]"):
            return format_html(
                '<span class="kent-badge kent-badge-muted kent-temp-badge">{}</span>',
                _("Temporary value"),
            )
        return ""


@admin.register(Page)
class PageAdmin(ModelAdmin):
    list_before_template = "admin/kent/page_head.html"
    kent_head_title = _("Pages")
    kent_head_subtitle = _("Manage the information and policy pages.")
    kent_head_count_label = _("pages")
    kent_head_add_url = "admin:core_page_add"
    kent_head_add_label = _("Add a page")
    list_display = ["title", "slug", "updated_at", "edit_button"]

    @display(description=_("action"))
    def edit_button(self, obj):
        url = reverse("admin:core_page_change", args=[obj.pk])
        return format_html(
            '<a class="kent-edit-btn" href="{}"><span class="material-symbols-outlined"'
            ' aria-hidden="true">edit</span>{}</a>',
            url,
            _("Edit page"),
        )
    fieldsets = [
        (_("Arabic"), {"classes": ["tab"], "fields": ["slug", "title_ar", "body_ar"]}),
        (_("English"), {"classes": ["tab"], "fields": ["title_en", "body_en"]}),
        (
            _("SEO"),
            {
                "classes": ["tab"],
                "fields": [
                    "seo_title_ar",
                    "seo_description_ar",
                    "seo_title_en",
                    "seo_description_en",
                ],
            },
        ),
    ]

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name in ("body_ar", "body_en"):
            kwargs["widget"] = WysiwygWidget
        return super().formfield_for_dbfield(db_field, request, **kwargs)


@admin.register(MediaSlot)
class MediaSlotAdmin(ModelAdmin):
    list_display = ["preview", "key", "status"]
    list_display_links = ["preview", "key"]
    fields = ["key", "image", "alt_ar", "alt_en"]

    @display(description="")
    def preview(self, obj):
        if not obj.image:
            return "—"
        return format_html(
            '<img src="{}" alt="" style="height:48px;width:80px;object-fit:cover;border-radius:4px">',
            obj.image.url,
        )

    @display(description=_("status"), label={_("Placeholder"): "warning", _("Uploaded"): "success"})
    def status(self, obj):
        return _("Uploaded") if obj.image else _("Placeholder")


# --------------------------------------------------------------------------- catalogue


def _catalogue_thumb(url, width=120, height=80):
    return format_html(
        '<img class="kent-thumb" src="{}" alt="" style="width:{}px;height:{}px;object-fit:cover">',
        url,
        width,
        height,
    )


def _catalogue_site_url(lang="ar"):
    return f"{settings.SITE_URL.rstrip('/')}/{lang}/catalogue"


@admin.register(Catalogue)
class CatalogueAdmin(SingletonModelAdmin, ModelAdmin):
    """Catalogue section on the home page + the online catalogue (pages are a separate list)."""

    change_form_before_template = "admin/kent/page_head.html"
    kent_head_title = _("Catalogue settings")
    kent_head_subtitle = _("Control how the catalogue and its pages appear on the site.")
    kent_head_history = True
    warn_unsaved_form = True
    class Media:
        js = ['admin/kent/catalogue-download-toggle.js']

    def get_urls(self):
        return [
            path('download-visibility/', self.admin_site.admin_view(self.download_visibility),
                 name='core_catalogue_download_visibility'),
        ] + super().get_urls()

    def download_visibility(self, request):
        if request.method != 'POST':
            return JsonResponse({'error': 'POST required'}, status=405)
        catalogue = Catalogue.get_solo()
        if not self.has_change_permission(request, catalogue):
            return JsonResponse({'error': 'Permission denied'}, status=403)
        value = request.POST.get('show_download')
        if value not in ('true', 'false'):
            return JsonResponse({'error': 'Invalid visibility'}, status=400)
        catalogue.show_download = value == 'true'
        catalogue.save(update_fields=['show_download', 'updated_at'])
        return JsonResponse({'show_download': catalogue.show_download})
    readonly_fields = ["visibility_hint", "pages_hint", "showcase_preview", "cover_preview"]
    fieldsets = [
        (
            _("Catalogue"),
            {
                "classes": ["tab"],
                "fields": ["is_visible", "visibility_hint", "pages_hint"],
                "description": _(
                    "Empty texts keep the approved design wording. The section sits on the home "
                    "page after “Complete your desk”; its order can also be changed in Home sections."
                ),
            },
        ),
        (
            _("Arabic"),
            {
                "classes": ["tab"],
                "fields": [
                    "eyebrow_ar",
                    "title_ar",
                    "tagline_ar",
                    "description_ar",
                    "browse_label_ar",
                    "highlights_ar",
                ],
            },
        ),
        (
            _("English"),
            {
                "classes": ["tab"],
                "fields": [
                    "eyebrow_en",
                    "title_en",
                    "tagline_en",
                    "description_en",
                    "browse_label_en",
                    "highlights_en",
                ],
            },
        ),
        (
            _("Images"),
            {
                "classes": ["tab"],
                "fields": [
                    "showcase_image",
                    "showcase_preview",
                    "cover_image",
                    "cover_preview",
                ],
            },
        ),
        (
            "تحميل الكتالوج",
            {
                "classes": ["tab"],
                "fields": ["show_download", "pdf", "download_label_ar", "download_label_en"],
                "description": "مفتاح إظهار الزر يحفظ حالته تلقائيًا، وتظهر رسالة تأكيد الحفظ تحته. رفع الملف أو تعديل نص الزر يحتاج الضغط على حفظ. إخفاء الزر يحتفظ بالملف.",
            },
        ),
    ]

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if field is not None and db_field.name == 'show_download':
            field.widget.attrs['data-save-url'] = reverse('admin:core_catalogue_download_visibility')
        if field is not None and db_field.name.endswith("_en"):
            field.widget.attrs["dir"] = "ltr"
        if field is not None and db_field.name.startswith(("description_", "highlights_")):
            field.widget.attrs["rows"] = 3
        return field

    @display(description=_("Shown on the home page"))
    def visibility_hint(self, obj):
        on = bool(obj and obj.is_visible)
        return format_html(
            '<div class="kent-cat-visibility">'
            '<span class="kent-badge {badgeclass}">{state}</span>'
            '<a class="kent-link" href="{order}">{order_label}</a>'
            "</div>",
            badgeclass="kent-badge-new" if on else "kent-badge-muted",
            state=_("Enabled") if on else _("Disabled"),
            order=reverse("admin:core_homesection_changelist"),
            order_label=_("Manage section order"),
        )

    @display(description=_("Catalogue pages"))
    def pages_hint(self, obj):
        count = CataloguePage.objects.count()
        return format_html(
            '<div class="kent-cat-card">'
            '<div class="kent-cat-card-head"><span class="material-symbols-outlined"'
            ' aria-hidden="true">menu_book</span>{title}<b>{count} {pages}</b></div>'
            '<div class="kent-cat-card-actions">'
            '<a class="kent-btn kent-btn-primary kent-btn-sm" href="{edit}">'
            '<span class="material-symbols-outlined" aria-hidden="true">edit</span>'
            "{edit_label} ({count})</a>"
            '<a class="kent-btn kent-btn-outline kent-btn-sm" href="{view}" target="_blank"'
            ' rel="noopener"><span class="material-symbols-outlined" aria-hidden="true">'
            "open_in_new</span>{view_label}</a>"
            "</div></div>",
            title=_("Catalogue pages"),
            count=count,
            pages=_("pages"),
            edit=reverse("admin:core_cataloguepage_changelist"),
            edit_label=_("Edit the catalogue pages"),
            view=_catalogue_site_url(),
            view_label=_("View the catalogue on the site"),
        )

    @display(description=_("Current book photo"))
    def showcase_preview(self, obj):
        url = (
            obj.showcase_image.url
            if obj and obj.showcase_image
            else (f"{settings.SITE_URL.rstrip('/')}/images/ref/catalogue-book.webp")
        )
        return _catalogue_thumb(url, 210, 148)

    @display(description=_("Current cover"))
    def cover_preview(self, obj):
        if not obj or not obj.cover_image:
            return _("The Kent logo cover with the catalogue title.")
        return _catalogue_thumb(obj.cover_image.url, 90, 120)


class CataloguePhotoInline(TabularInline):
    model = CataloguePhoto
    extra = 0
    ordering_field = "order"
    hide_ordering_field = True
    verbose_name_plural = _("Detail photos (up to 4 look best)")
    fields = ["preview", "image", "caption_ar", "caption_en", "order"]
    readonly_fields = ["preview"]

    @display(description=_("preview"))
    def preview(self, obj):
        return _catalogue_thumb(obj.image.url, 72, 56) if obj and obj.image else "—"


@admin.register(CataloguePage)
class CataloguePageAdmin(ModelAdmin):
    """The pages of the online catalogue, in drag order: set name, photos, link to the set."""

    inlines = [CataloguePhotoInline]
    warn_unsaved_form = True
    ordering_field = "order"
    hide_ordering_field = True
    list_display = ["preview", "title", "product", "photo_count", "is_visible"]
    list_display_links = ["preview", "title"]
    list_editable = ["is_visible"]
    search_fields = ["title_ar", "title_en"]
    autocomplete_fields = ["product"]
    actions_list = ["fill_from_sets", "open_catalogue"]
    readonly_fields = ["preview_large"]
    fieldsets = [
        (
            _("Page"),
            {"fields": [("title_ar", "title_en"), ("subtitle_ar", "subtitle_en"), "is_visible"]},
        ),
        (_("Photos & link"), {"fields": ["image", "preview_large", "product"]}),
    ]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("product").prefetch_related("photos")

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if field is not None and db_field.name.startswith("subtitle_"):
            field.widget.attrs["rows"] = 2
        if field is not None and db_field.name.endswith("_en"):
            field.widget.attrs["dir"] = "ltr"
        return field

    @display(description="")
    def preview(self, obj):
        return _catalogue_thumb(obj.image.url) if obj.image else "—"

    @display(description=_("Current main photo"))
    def preview_large(self, obj):
        return _catalogue_thumb(obj.image.url, 240, 160) if obj and obj.image else "—"

    @display(description=_("Detail photos"))
    def photo_count(self, obj):
        return len(obj.photos.all())

    @action(
        description=_("Add pages from the current sets"), icon="auto_stories", permissions=["add"]
    )
    def fill_from_sets(self, request):
        from .catalogue import pages_from_sets

        created = pages_from_sets()
        if created:
            messages.success(
                request,
                _("%(count)s pages were added from the sets. Review the names and photos.")
                % {"count": created},
            )
        else:
            messages.info(request, _("Every published set already has a catalogue page."))
        return redirect(reverse("admin:core_cataloguepage_changelist"))

    @action(description=_("View the catalogue on the site"), icon="open_in_new")
    def open_catalogue(self, request):
        return redirect(_catalogue_site_url())
