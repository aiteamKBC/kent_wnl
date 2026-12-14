"""Unpublish only sets outside the user's reviewed folder manifest and their exclusive pieces."""

import json
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import Collection, Product, SetComponent


class Command(BaseCommand):
    help = "Hide unready sets and exclusive pieces, preserving records for later."

    def handle(self, *args, **options):
        manifest = json.loads(
            Path(__file__).with_name("set_photos.json").read_text(encoding="utf-8")
        )
        keep = {entry["slug"] for entry in manifest}
        outside_sets = Product.objects.filter(is_full_set=True).exclude(slug__in=keep)
        hidden_sets = outside_sets.filter(is_active=True)
        set_ids = list(hidden_sets.values_list("id", flat=True))
        kept_pieces = SetComponent.objects.filter(set__slug__in=keep).values_list(
            "piece_id", flat=True
        )
        exclusive = (
            SetComponent.objects.filter(set_id__in=set_ids)
            .exclude(piece_id__in=kept_pieces)
            .values_list("piece_id", flat=True)
        )
        targets = Product.objects.filter(pk__in=[*set_ids, *exclusive], is_active=True)
        records = list(targets.values("id", "slug", "is_active", "collection_id"))
        folder = Path(settings.BASE_DIR) / "photo-import-backups"
        folder.mkdir(exist_ok=True)
        backup = folder / (
            datetime.now().strftime("%Y%m%d-%H%M%S") + "-visibility.json"
        )
        with transaction.atomic():
            backup.write_text(
                json.dumps({"products": records}, indent=2), encoding="utf-8"
            )
            targets.update(is_active=False)
            empty_collections = Collection.objects.filter(
                pk__in=outside_sets.values_list("collection_id", flat=True),
                is_active=True,
            ).exclude(products__is_active=True)
            collection_records = list(
                empty_collections.values("id", "slug", "is_active")
            )
            backup.write_text(
                json.dumps(
                    {"products": records, "collections": collection_records}, indent=2
                ),
                encoding="utf-8",
            )
            empty_collections.update(is_active=False)
        self.stdout.write(f"Hidden {len(collection_records)} empty collections.")
        self.stdout.write(
            f"Hidden {len(set_ids)} sets and {len(records) - len(set_ids)} exclusive pieces. Backup: {backup}"
        )
        self.stdout.write(
            "Remaining active full sets: "
            + str(Product.objects.filter(is_full_set=True, is_active=True).count())
        )
