"""Read-only verification of live set-to-nameplate mappings and reference geometry."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
import django
django.setup()
from django.db import connection, transaction
from apps.catalog.models import Product
from apps.core.models import SiteSettings
from apps.orders.engraving import resolve_nameplate, validated_details

faces = json.loads((ROOT / 'frontend/src/lib/referenceNameplateFaces.json').read_text('utf8'))
rows = []
with transaction.atomic():
    with connection.cursor() as cursor:
        cursor.execute('SET TRANSACTION READ ONLY')
    for product in Product.objects.filter(is_active=True, is_full_set=True).select_related('product_type', 'default_finish'):
        plate = resolve_nameplate(product)
        record = {'set': product.slug, 'nameplate': plate.slug if plate else None, 'personalizable': product.can_personalize}
        if plate:
            details = validated_details(product, {'line1': 'Ahmed', 'style': 'classic'}, product.default_finish)
            record['image'] = details['nameplate_image']
            assert any(key in details['nameplate_image'] for key in faces), product.slug
            assert product.can_personalize, product.slug
        else:
            assert not product.can_personalize, product.slug
        rows.append(record)
    settings = SiteSettings.objects.first()
    report = {'sets': len(rows), 'sets_with_nameplates': sum(bool(r['nameplate']) for r in rows),
              'personalization_fee_configured': settings.personalization_fee_egp is not None, 'products': rows}
(ROOT / 'output/engraving-preview/catalog-verification.json').write_text(json.dumps(report, indent=2), encoding='utf8')
print(json.dumps({k:v for k,v in report.items() if k != 'products'}))
