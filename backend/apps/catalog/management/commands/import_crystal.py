import json
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import CrystalImage, CrystalProduct


class Command(BaseCommand):
    help = "Import the 12 existing crystal products without overwriting admin edits."

    @transaction.atomic
    def handle(self, *args, **options):
        records = json.loads(Path(__file__).with_name("crystal_seed.json").read_text(encoding="utf-8"))
        source = Path(settings.BASE_DIR).parent / "frontend" / "public"
        for record in records:
            for name in [record["cover"], *record["images"]]:
                if not (source / name.lstrip("/")).is_file():
                    raise FileNotFoundError(name)
        added = 0
        for index, record in enumerate(records):
            if CrystalProduct.objects.filter(slug=record["slug"]).exists():
                continue
            p = CrystalProduct(
                slug=record["slug"], name_ar=record["name"]["ar"], name_en=record["name"]["en"],
                description_ar=record["description"]["ar"], description_en=record["description"]["en"],
                color=record["color"], price=record["price"], is_featured=record["featured"], order=index,
            )
            with (source / record["cover"].lstrip("/")).open("rb") as f:
                p.cover.save(Path(record["cover"]).name, File(f), save=False)
            p.save()
            for position, name in enumerate(record["images"]):
                image = CrystalImage(product=p, order=position)
                with (source / name.lstrip("/")).open("rb") as f:
                    image.image.save(Path(name).name, File(f), save=False)
                image.save()
            added += 1
        self.stdout.write(self.style.SUCCESS(f"Imported {added}; total {CrystalProduct.objects.count()} crystal products."))
