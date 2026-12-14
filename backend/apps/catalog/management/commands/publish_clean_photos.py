"""Publish reviewed photos without measurement overlays; preserve archived originals."""
import hashlib
import json
from datetime import datetime
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import models, transaction

from apps.catalog.models import Product, ProductImage


class Command(BaseCommand):
    help = __doc__

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')

    def handle(self, *args, **options):
        mapping = json.loads(Path(__file__).with_name('clean_photos.json').read_text())
        root = Path(settings.PUBLIC_MEDIA_ROOT)
        products = list(Product.objects.filter(slug__in=mapping).prefetch_related('images'))
        if len(products) != 237:
            raise CommandError(f'Expected 237 reviewed products, got {len(products)}')
        for name in mapping.values():
            if not (root / name).is_file():
                raise CommandError(f'Missing clean file: {name}')
        images = list(ProductImage.objects.filter(product__in=products))
        # Match copied files in editorial content, not only identical storage paths.
        hashes = {}
        for product in sorted(products, key=lambda p: not p.is_full_set):
            folder = root / 'products' / product.slug
            for file in folder.glob('*'):
                if file.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp'):
                    hashes[hashlib.sha256(file.read_bytes()).hexdigest()] = mapping[product.slug]
        updates = []
        unmatched = []
        for model in apps.get_models():
            if model._meta.app_label not in ('core', 'catalog') or model in (Product, ProductImage):
                continue
            fields = [f for f in model._meta.fields if isinstance(f, models.ImageField)]
            if not fields:
                continue
            for obj in model.objects.all():
                for field in fields:
                    value = getattr(obj, field.name)
                    if not value:
                        continue
                    file = root / value.name
                    if not file.is_file():
                        continue
                    replacement = hashes.get(hashlib.sha256(file.read_bytes()).hexdigest())
                    if model._meta.label == 'core.CataloguePage' and obj.product_id:
                        product = next((p for p in products if p.pk == obj.product_id), None)
                        if product:
                            replacement = mapping[product.slug]
                    if replacement and replacement != value.name:
                        updates.append((obj, field.name, value.name, replacement))
                    elif not replacement:
                        unmatched.append({'model': model._meta.label, 'id': obj.pk, 'field': field.name, 'image': value.name})
        report = {'products': len(products), 'archived_images': len(images), 'editorial_updates': len(updates), 'other_images': unmatched}
        if not options['apply']:
            self.stdout.write(json.dumps(report, ensure_ascii=True))
            return
        backup_dir = Path(settings.BASE_DIR) / 'photo-import-backups'
        backup_dir.mkdir(exist_ok=True)
        backup = backup_dir / (datetime.now().strftime('%Y%m%d-%H%M%S') + '-clean-photos.json')
        backup.write_text(json.dumps({
            'products': list(Product.objects.filter(pk__in=[p.pk for p in products]).values('id', 'slug', 'card_image')),
            'images': list(ProductImage.objects.filter(pk__in=[i.pk for i in images]).values()),
            'editorial': [{'model':o._meta.label,'id':o.pk,'field':f,'before':old,'after':new} for o,f,old,new in updates],
        }, default=str, ensure_ascii=False, indent=2), encoding='utf-8')
        with transaction.atomic():
            ProductImage.objects.filter(product__in=products).update(is_visible=False, is_primary=False)
            changed = []
            created = []
            for product in products:
                name = mapping[product.slug]
                photo = next((i for i in product.images.all() if i.image.name == name), None)
                if photo is None:
                    photo = ProductImage(product=product, image=name, finish_id=product.default_finish_id, alt=product.name)
                photo.is_visible = True
                photo.is_primary = True
                photo.order = 0
                if photo.pk:
                    changed.append(photo)
                else:
                    created.append(photo)
                product.card_image = name
            ProductImage.objects.bulk_update(changed, ['is_visible', 'is_primary', 'order'])
            ProductImage.objects.bulk_create(created)
            Product.objects.bulk_update(products, ['card_image'])
            for obj, field, _old, new in updates:
                setattr(obj, field, new)
                obj.save(update_fields=[field])
        report['backup'] = str(backup)
        self.stdout.write(json.dumps(report, ensure_ascii=True))
