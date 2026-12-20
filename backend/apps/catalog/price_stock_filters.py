"""Display-only categories for the editable prices and stock list."""

from django.db.models import Q
from django.utils.translation import get_language
from unfold.contrib.filters.admin import DropdownFilter


class PriceStockCategoryFilter(DropdownFilter):
    title = "نوع المنتج"
    parameter_name = "kind"

    categories = (
        ("full-sets", "الأطقم الكاملة", "Full sets"),
        ("desk-pads", "دسك باد", "Desk pads"),
        ("nameplates", "لوحات الأسماء", "Nameplates"),
        ("pens", "الأقلام", "Pens"),
        ("pen-holders", "حوامل الأقلام", "Pen holders"),
        ("pen-boxes", "علب الأقلام", "Pen boxes"),
        ("tissue-boxes", "علب المناديل", "Tissue boxes"),
        ("trays-files", "صواني وحوامل الملفات", "Trays and file holders"),
        ("accessories", "الإكسسوارات", "Accessories"),
    )

    def lookups(self, request, model_admin):
        ar = (get_language() or "ar").startswith("ar")
        self.title = "نوع المنتج" if ar else "Product category"
        return [(key, arabic if ar else english) for key, arabic, english in self.categories]

    @classmethod
    def piece_categories(cls):
        # Existing boxes use stable imported slugs. Dedicated product types also
        # work for new products; no database reclassification is necessary.
        categories = {
            key: Q(product_type__slug=key)
            for key, _, _ in cls.categories
            if key not in ("full-sets", "accessories")
        }
        categories["tissue-boxes"] |= Q(product_type__slug="boxes", slug__endswith="-tissue-box")
        categories["pen-boxes"] |= Q(product_type__slug="boxes", slug__endswith="-pen-box")
        classified = Q(pk__in=[])
        for condition in categories.values():
            classified |= condition
        # Card/stamp boxes and any other pieces remain accessible here.
        categories["accessories"] = ~classified
        return categories

    def queryset(self, request, queryset):
        value = self.value()
        if value in ("full-sets", "sets"):
            return queryset.filter(is_full_set=True)
        if value == "pieces":  # Preserve old bookmarked URLs.
            return queryset.filter(is_full_set=False)
        condition = self.piece_categories().get(value)
        if condition is not None:
            return queryset.filter(condition, is_full_set=False)
        return queryset
