"""Read the model assignments needed for the Trust Black import."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
import django

django.setup()
from apps.catalog.models import Product

for product in Product.objects.filter(collection__slug__in=["trust-black", "linora"]).prefetch_related("components__piece"):
    print(json.dumps({
        "slug": product.slug, "name": product.name, "model": product.model_3d.name,
        "material": product.model_material, "full_set": product.is_full_set,
        "components": [c.piece.slug for c in product.components.all()],
    }, ensure_ascii=False))
