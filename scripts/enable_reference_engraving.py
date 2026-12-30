"""Enable engraving for reference sets with a plate and for standalone nameplates."""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
import django
django.setup()
from django.db import transaction
from apps.catalog.models import Product
from apps.orders.engraving import resolve_nameplate

parser = argparse.ArgumentParser()
parser.add_argument('--apply', action='store_true')
args = parser.parse_args()
plan = json.loads((ROOT / 'output/catalog-reference-20261227/plan.json').read_text('utf8'))
changes = []
with transaction.atomic():
    products = Product.objects.filter(is_active=True, slug__in=[p['slug'] for p in plan['products']]).select_related('product_type')
    if args.apply:
        products = products.select_for_update(of=('self',))
    for product in products:
        if not product.is_full_set and product.product_type.slug != 'nameplates':
            continue
        enabled = resolve_nameplate(product) is not None
        if enabled != product.is_personalizable:
            changes.append({'id': product.pk, 'slug': product.slug, 'before': product.is_personalizable, 'after': enabled})
    if args.apply and changes:
        backup = ROOT / 'output/engraving-preview/personalization-flags-before.json'
        with backup.open('x', encoding='utf8') as stream:
            json.dump(changes, stream, indent=2)
        for change in changes:
            Product.objects.filter(pk=change['id']).update(is_personalizable=change['after'])
print(json.dumps({'applied': args.apply, 'changes': changes}))
