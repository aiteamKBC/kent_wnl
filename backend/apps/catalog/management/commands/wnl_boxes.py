"""One-off, reversible correction for the four photographed WNL desk boxes."""
import json
import os
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.catalog.models import Product, ProductImage


BOXES = {
    "trust-black-stamp-box": ("علبة مكتب تراست أسود", "Trust Black desk box"),
    "silver-stamp-box": ("علبة مكتب تراست فضي", "Trust Silver desk box"),
    "trust-stamp-box": ("علبة مكتب تراست زيتي", "Trust Olive desk box"),
    "trust-brown-stamp-box": ("علبة مكتب تراست بني محمر", "Trust Reddish Brown desk box"),
}
OLD = ("سكين فتح الأظرف", "Letter opener")


def plan():
    changes = []
    for slug, names in BOXES.items():
        product = Product.objects.select_for_update().get(slug=slug)
        if (product.name_ar, product.name_en) not in (OLD, names):
            raise CommandError(f"Unexpected product name: {slug}")
        photos = ProductImage.objects.select_for_update().filter(product=product, is_visible=True)
        if not photos.exists():
            raise CommandError(f"No public photo: {slug}")
        for row, field in [(product, "name"), *((photo, "alt") for photo in photos)]:
            before, after = {}, {}
            for lang, new in zip(("ar", "en"), names):
                key = f"{field}_{lang}"
                old = getattr(row, key)
                if old != new and (not old or old.strip() in OLD):
                    before[key], after[key] = old, new
            if before:
                changes.append(dict(slug=slug, pk=row.pk, field=field, before=before, after=after))
    return changes


def write(changes, reverse=False):
    for change in changes:
        slug, field = change["slug"], change["field"]
        if slug not in BOXES or field not in ("name", "alt"):
            raise CommandError("Invalid backup scope")
        old, new = change["before"], change["after"]
        allowed = dict(zip((field + "_ar", field + "_en"), BOXES[slug]))
        if not old or old.keys() != new.keys() or not new.items() <= allowed.items():
            raise CommandError("Invalid backup fields")
        if field == "name":
            rows = Product.objects.filter(slug=slug)
        else:
            rows = ProductImage.objects.filter(product__slug=slug)
        query = rows.select_for_update().filter(pk=change["pk"])
        current = query.values(*old).get()
        expected, target = (new, old) if reverse else (old, new)
        if current == target:
            continue
        if current != expected or query.update(**target) != 1:
            raise CommandError(f"Concurrent edit: {slug}")


class Command(BaseCommand):
    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group()
        group.add_argument("--apply", type=Path, metavar="NEW_BACKUP")
        group.add_argument("--restore", type=Path, metavar="BACKUP")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["restore"]:
            write(json.loads(options["restore"].read_text(encoding="utf8")), reverse=True)
            self.stdout.write("WNL box names restored")
            return
        changes = plan()
        self.stdout.write(f"WNL boxes: {len(changes)} changed rows")
        if options["apply"]:
            path = options["apply"]
            with path.open("x", encoding="utf8") as backup:
                json.dump(changes, backup)
                backup.flush()
                os.fsync(backup.fileno())
            write(changes)
