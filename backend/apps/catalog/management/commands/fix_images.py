"""
Fix missing images across the catalog:

1. For every set without ProductImage records → create one from its first
   component piece's primary image (copies the file into the set's own folder).
2. Clear broken card_image references (pointing to files that don't exist).
3. For every collection without a cover_image → use the first piece's image
   from that collection (copies the file into the collection's folder).

Safe to run multiple times: skips sets/collections that already have images.
"""

import shutil
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from apps.catalog.models import Collection, Product, ProductImage
from apps.core.imaging import generate_renditions


def _primary_image(product):
    """Return the primary ProductImage for a product, or the first one."""
    images = list(product.images.all())
    return next((i for i in images if i.is_primary), images[0] if images else None)


class Command(BaseCommand):
    help = "Fix missing set and collection images"

    def handle(self, *args, **options):
        media = Path(settings.STORAGES["default"]["OPTIONS"]["location"])
        self._fix_sets(media)
        self._fix_card_images(media)
        self._fix_collections(media)

    def _fix_sets(self, media: Path):
        """Create a ProductImage for every set that has none, using its first piece's image."""
        sets = (
            Product.objects.filter(is_full_set=True)
            .select_related("collection")
            .prefetch_related(
                "images",
                "components__piece__images",
            )
            .order_by("collection__order", "order")
        )

        for s in sets:
            if s.images.exists():
                self.stdout.write(f"  skip {s.slug} (already has images)")
                continue

            # Find first component piece with an image
            img = None
            for comp in s.components.select_related("piece").prefetch_related("piece__images").all():
                img = _primary_image(comp.piece)
                if img:
                    break

            if not img:
                self.stdout.write(self.style.WARNING(f"  {s.slug}: no piece images to use"))
                continue

            # Copy the file into the set's own product folder
            src = media / img.image.name
            if not src.exists():
                self.stdout.write(self.style.WARNING(f"  {s.slug}: source missing {img.image.name}"))
                continue

            dest_dir = media / "products" / s.slug
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / src.name
            if not dest.exists():
                shutil.copy2(src, dest)

            rel_path = f"products/{s.slug}/{src.name}"
            pi = ProductImage.objects.create(
                product=s,
                image=rel_path,
                alt=s.name,
                order=0,
                is_primary=True,
            )
            self.stdout.write(self.style.SUCCESS(f"  {s.slug} ← {rel_path} (ProductImage #{pi.pk})"))
            try:
                generate_renditions("catalog.ProductImage", pi.pk, force=True)
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"    renditions skipped: {e}"))

    def _fix_card_images(self, media: Path):
        """Clear card_image on sets where the referenced file doesn't exist."""
        self.stdout.write("\nFixing broken card_image references...")
        sets = Product.objects.filter(is_full_set=True).exclude(card_image="")
        for s in sets:
            path = media / s.card_image.name
            if not path.exists():
                self.stdout.write(self.style.WARNING(f"  {s.slug}: clearing broken card_image {s.card_image.name}"))
                s.card_image = ""
                s.save(update_fields=["card_image", "updated_at"])

    def _fix_collections(self, media: Path):
        """Set cover_image and hero_image on collections that have neither."""
        self.stdout.write("\nFixing collection images...")
        for coll in Collection.objects.all():
            if coll.cover_image and coll.hero_image:
                self.stdout.write(f"  skip {coll.slug} (already has images)")
                continue

            # Find the best image from this collection's products
            img = None
            # First try: full set's first piece
            full_set = (
                Product.objects.filter(collection=coll, is_full_set=True, is_active=True)
                .prefetch_related("components__piece__images")
                .order_by("order")
                .first()
            )
            if full_set:
                for comp in (
                    full_set.components.select_related("piece")
                    .prefetch_related("piece__images")
                    .all()
                ):
                    img = _primary_image(comp.piece)
                    if img:
                        break

            # Fallback: first active piece in this collection
            if not img:
                piece = (
                    Product.objects.filter(collection=coll, is_full_set=False, is_active=True)
                    .prefetch_related("images")
                    .order_by("order")
                    .first()
                )
                if piece:
                    img = _primary_image(piece)

            if not img:
                self.stdout.write(self.style.WARNING(f"  {coll.slug}: no product images to use"))
                continue

            src = media / img.image.name
            if not src.exists():
                self.stdout.write(self.style.WARNING(f"  {coll.slug}: source missing {img.image.name}"))
                continue

            dest_dir = media / "collections" / coll.slug
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / src.name
            if not dest.exists():
                shutil.copy2(src, dest)

            rel_path = f"collections/{coll.slug}/{src.name}"
            updated = []
            if not coll.cover_image:
                coll.cover_image = rel_path
                updated.append("cover_image")
            if not coll.hero_image:
                coll.hero_image = rel_path
                updated.append("hero_image")
            updated.append("updated_at")
            coll.save(update_fields=updated)
            self.stdout.write(self.style.SUCCESS(f"  {coll.slug} ← {rel_path}"))

            try:
                generate_renditions("catalog.Collection", coll.pk, force=True)
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"    renditions skipped: {e}"))
