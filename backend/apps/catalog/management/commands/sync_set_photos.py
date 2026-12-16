"""Import the reviewed desktop set photos without deleting catalog records."""

import json
import shutil
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.catalog.models import Product, ProductImage


class Command(BaseCommand):
    help = "Sync reviewed full-set and piece photos; keep prices, names and components."

    def add_arguments(self, parser):
        parser.add_argument("--source", required=True)
        parser.add_argument("--fallback-media")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        source = Path(options["source"])
        manifest = json.loads(
            Path(__file__).with_name("set_photos.json").read_text(encoding="utf-8")
        )
        root = Path(settings.PUBLIC_MEDIA_ROOT)
        products = {
            p.slug: p for p in Product.objects.prefetch_related("components").all()
        }
        images = list(ProductImage.objects.all())
        by_product = defaultdict(list)
        for image in images:
            by_product[image.product_id].append(image)
        assignments = {}
        sets = []
        missing_pieces = []
        for entry in manifest:
            product = products.get(entry["slug"])
            if product is None:
                raise CommandError(f"Missing set: {entry['slug']}")
            folder = source / entry["folder"]
            assignments[product.slug] = folder / entry["hero"]
            sets.append(product)
            members = {component.piece_id for component in product.components.all()}
            for slug, filename in entry["pieces"].items():
                piece = products.get(slug)
                if piece is None or piece.pk not in members:
                    missing_pieces.append(slug)
                    continue
                assignments[slug] = folder / filename
        for slug, photo in assignments.items():
            if not photo.is_file():
                raise CommandError(f"Missing photo for {slug}: {photo}")

        self.stdout.write(
            f"Reviewed: {len(sets)} full sets, {len(assignments) - len(sets)} pieces"
        )
        if missing_pieces:
            self.stdout.write(
                "Unmatched piece names (kept unchanged): " + ", ".join(missing_pieces)
            )
        if options["dry_run"]:
            for slug, photo in assignments.items():
                self.stdout.write(f"{slug} <- {photo.parent.name}/{photo.name}")
            return

        backup_dir = Path(settings.BASE_DIR) / "photo-import-backups"
        backup_dir.mkdir(exist_ok=True)
        backup = backup_dir / (datetime.now().strftime("%Y%m%d-%H%M%S") + ".json")
        backup.write_text(
            json.dumps(
                {
                    "images": list(
                        ProductImage.objects.values(
                            "id",
                            "product_id",
                            "image",
                            "image_url",
                            "is_primary",
                            "order",
                            "alt",
                            "finish_id",
                        )
                    ),
                    "cards": list(
                        Product.objects.filter(pk__in=[p.pk for p in sets]).values(
                            "id", "card_image"
                        )
                    ),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        # Repair existing file references from the earlier local checkout, without replacing files.
        fallback = (
            Path(options["fallback_media"]) if options["fallback_media"] else None
        )
        restored = 0
        if fallback:
            names = {i.image.name for i in images if i.image}
            names.update(p.card_image.name for p in products.values() if p.card_image)
            for name in names:
                dest = root / name
                src = fallback / name
                if not dest.exists() and src.is_file():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dest)
                    restored += 1

        changed = []
        created = []
        for slug, photo in assignments.items():
            product = products[slug]
            existing = by_product[product.pk]
            primary = next(
                (i for i in existing if i.is_primary), existing[0] if existing else None
            )
            if primary is None:
                primary = ProductImage(
                    product=product, finish_id=product.default_finish_id
                )
                created.append(primary)
                images.append(primary)
            relative = (
                f"products/{slug}/reviewed-{photo.stat().st_size}{photo.suffix.lower()}"
            )
            dest = root / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(photo, dest)
            primary.image = relative
            primary.image_url = ""
            primary.alt = product.name
            primary.is_primary = True
            primary.order = 0
            if primary.pk:
                changed.append(primary)
            if product in sets:
                product.card_image = relative
        with transaction.atomic():
            ProductImage.objects.bulk_update(
                changed, ["image", "image_url", "alt", "is_primary", "order"]
            )
            ProductImage.objects.bulk_create(created)
            Product.objects.bulk_update(sets, ["card_image"])

        # Generate synchronously; URLs are not left waiting for a background worker.
        failed = []
        for obj in [*images, *sets]:
            for field, names in getattr(type(obj), "RENDITIONS", {}).items():
                file = getattr(obj, field)
                if not file or not file.storage.exists(file.name):
                    continue
                for name in names:
                    try:
                        getattr(obj, f"{field}_{name}").generate()
                    except Exception as error:  # noqa: BLE001 - report all failed files before exiting
                        failed.append(f"{obj.pk}/{field}/{name}: {error}")
        self.stdout.write(f"Backup: {backup}")
        self.stdout.write(
            f"Restored {restored} files; updated {len(changed)} photo records."
        )
        if failed:
            raise CommandError("\n".join(failed))
        self.stdout.write(
            self.style.SUCCESS("Photos and responsive renditions are ready.")
        )
