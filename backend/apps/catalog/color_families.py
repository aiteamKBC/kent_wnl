"""Presentation groups only: every colour keeps its own product and stock."""

COLOR_FAMILIES = {
    "trust": ("trust", "silver", "trust-black", "trust-brown"),
    "doba": ("doba", "green"),
}

# Listing identity is broader than colour identity: configurations belong inside
# a set. Keep colour families unchanged because piece suffixes differ by design.
SET_LISTING_FAMILIES = {
    **dict.fromkeys(('leyenda', 'leyenda-black', 'leyenda-brown',
                     'leyenda-brown-base', 'leyenda-brown-oval',
                     'leyenda-brown-nameplate', 'leyenda-brown-crystal',
                     'leyenda-black-crystal'), 'leyenda'),
    **dict.fromkeys(('lilac', 'lilac-brown', 'lilac-clock', 'lilac-brown-clock'), 'lilac'),
    **dict.fromkeys(('doba', 'green', 'silver-v2', 'cardian-bino', 'quadrad'), 'cardian'),
}


def family_of(collection):
    if collection.color_family:
        return collection.color_family
    for key, members in COLOR_FAMILIES.items():
        if collection.slug in members:
            return key
    return collection.color_family or collection.slug


def grouped_sets(queryset):
    """Choose one matching set per family before pagination, preserving sort order."""
    seen, ids = set(), []
    # Select grouping metadata only. Iterating full products also prefetched every
    # image/finish before pagination and then fetched the selected page again.
    rows = queryset.values_list('pk', 'collection__slug', 'collection__color_family', 'is_full_set')
    for pk, slug, custom_family, is_full_set in rows:
        key = custom_family or next((name for name, members in COLOR_FAMILIES.items() if slug in members), slug)
        if is_full_set and slug in SET_LISTING_FAMILIES:
            key = SET_LISTING_FAMILIES[slug]
        if key not in COLOR_FAMILIES and not custom_family and slug not in SET_LISTING_FAMILIES:
            ids.append(pk)
            continue
        if not is_full_set or key not in seen:
            ids.append(pk)
        if is_full_set:
            seen.add(key)
    return queryset.filter(pk__in=ids)


def piece_key(product):
    prefix = product.collection.slug + "-"
    return product.slug.removeprefix(prefix) if product.slug.startswith(prefix) else None


def grouped_pieces(queryset):
    """Collapse only the same colour variants exposed by piece_color_variants.

    Names alone are not identities: unrelated pieces may share a PDF caption.
    """
    seen, ids = set(), []
    for pk, slug, collection, custom_family, kind, variant_group in queryset.values_list(
        'pk', 'slug', 'collection__slug', 'collection__color_family', 'product_type_id', 'variant_group'
    ):
        family = custom_family or next((k for k, members in COLOR_FAMILIES.items() if collection in members), None)
        prefix = collection + '-'
        key = (family, kind, slug[len(prefix):]) if family and slug.startswith(prefix) else ('product', pk)
        if variant_group:
            key = ('variant', kind, variant_group)
        if key not in seen:
            seen.add(key)
            ids.append(pk)
    return queryset.filter(pk__in=ids)
