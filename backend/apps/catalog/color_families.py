"""Presentation groups only: every colour keeps its own product and stock."""

COLOR_FAMILIES = {
    "trust": ("trust", "silver", "trust-black", "trust-brown"),
    "doba": ("doba", "green"),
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
        if key not in COLOR_FAMILIES and not custom_family:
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
