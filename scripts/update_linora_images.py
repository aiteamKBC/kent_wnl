"""Apply the approved Linora photos to existing rows, preserving all other data.

Run from backend: python manage.py shell -c "exec(open('../scripts/update_linora_images.py').read())"
Uploads and verifies versioned files before atomically switching database references.
Original storage objects and hidden gallery images are retained for rollback.
"""

import hashlib
import json
from io import BytesIO
from pathlib import Path

from PIL import Image

from django.core.files.base import ContentFile
from django.db import transaction

from apps.catalog.models import Collection, Product, ProductImage
from apps.core.imaging import RENDITION_WIDTHS

ROOT = Path.cwd().parent
BACKUP = ROOT / "backups/linora-20261223"
RECORDS = [
    (65, 666, "linora-set", "products/linora-set/reviewed-391906.png"),
    (55, 730, "linora-desk-pad", "products/linora-desk-pad/Kent-Linora-01-desk-pad-bg.png"),
]


def snapshot():
    return {
        "products": list(Product.objects.filter(pk__in=[55, 65]).order_by("pk").values()),
        "images": list(ProductImage.objects.filter(product_id__in=[55, 65]).order_by("pk").values()),
        "collection": list(Collection.objects.filter(pk=12).values()),
    }


before = snapshot()
backup_path = BACKUP / "database-immediately-before.json"
if not backup_path.exists():
    backup_path.write_text(json.dumps(before, default=str, ensure_ascii=False, indent=2), encoding="utf-8")

prepared = []
for product_id, image_id, slug, old in RECORDS:
    product = Product.objects.get(pk=product_id, slug=slug)
    image = ProductImage.objects.get(pk=image_id, product=product, is_primary=True, is_visible=True)
    interim = f"products/{slug}/approved-20261223.webp"
    new = f"products/{slug}/approved-20261223-r2.webp"
    assert image.image.name in (old, interim, new) and product.card_image.name in (old, interim, new)
    storage = image.image.storage
    # Preserve the previous stored original in the local rollback folder as well.
    backup_image = BACKUP / f"{slug}-previous.png"
    if not backup_image.exists():
        with storage.open(old, "rb") as stream:
            backup_image.write_bytes(stream.read())
    content = (ROOT / f"frontend/src/assets/product-cutouts/{slug}-20261223.webp").read_bytes()
    if not storage.exists(new):
        assert storage.save(new, ContentFile(content)) == new
    with storage.open(new, "rb") as stream:
        assert hashlib.sha256(stream.read()).digest() == hashlib.sha256(content).digest()
    # Prepare responsive renditions before any live references point at the new file.
    for size in RENDITION_WIDTHS:
        # Supabase returns a temporary stream; imagekit closes it after each spec.
        # Each rendition needs a fresh FieldFile instead of reopening that stream.
        image = ProductImage.objects.get(pk=image_id)
        image.image = new
        rendition = getattr(image, f"image_{size}")
        rendition_name = rendition.name.replace("\\", "/")
        # Serialize explicitly: ImageKit's generated stream was uploaded empty by
        # this storage adapter. Never publish references until bytes are verified.
        with Image.open(BytesIO(content)) as original:
            resized = original.convert("RGBA")
            resized.thumbnail((RENDITION_WIDTHS[size], 100000), Image.Resampling.LANCZOS)
            output = BytesIO()
            resized.save(output, "WEBP", quality=82, method=4)
        encoded = output.getvalue()
        assert len(encoded) > 100
        if not rendition.storage.exists(rendition_name):
            assert rendition.storage.save(rendition_name, ContentFile(encoded)) == rendition_name
        with rendition.storage.open(rendition_name, "rb") as stream:
            stored = stream.read()
        assert hashlib.sha256(stored).digest() == hashlib.sha256(encoded).digest()
        assert Image.open(BytesIO(stored)).convert("RGBA").getchannel("A").getextrema() == (0, 255)
    prepared.append((product_id, image_id, old, interim, new))

with transaction.atomic():
    for product_id, image_id, old, interim, new in prepared:
        product = Product.objects.select_for_update().get(pk=product_id)
        image = ProductImage.objects.select_for_update().get(pk=image_id)
        assert product.card_image.name in (old, interim, new) and image.image.name in (old, interim, new)
        Product.objects.filter(pk=product_id).update(card_image=new)
        ProductImage.objects.filter(pk=image_id).update(image=new)
    collection = Collection.objects.select_for_update().get(pk=12, slug="linora")
    old, interim, new = prepared[0][2:]
    assert collection.cover_image.name in (old, interim, new) and collection.hero_image.name in (old, interim, new)
    Collection.objects.filter(pk=12).update(cover_image=new, hero_image=new)
    after = snapshot()
    # Prove that only the six requested image-reference fields changed.
    changes = []
    for group in before:
        assert len(before[group]) == len(after[group])
        for previous, current in zip(before[group], after[group], strict=True):
            assert previous["id"] == current["id"]
            for field in previous:
                if previous[field] != current[field]:
                    assert field in {"card_image", "image", "cover_image", "hero_image"}
                    changes.append([group, previous["id"], field, previous[field], current[field]])
    assert len(changes) in (0, 6), changes

(BACKUP / "database-after.json").write_text(json.dumps(after, default=str, ensure_ascii=False, indent=2), encoding="utf-8")
(BACKUP / "changes.json").write_text(json.dumps(changes, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Verified uploads and renditions; updated {len(changes)} image references. Other data unchanged.")
