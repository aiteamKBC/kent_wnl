"""Read-only checks of reference galleries, admin previews and public image URLs."""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
import django
django.setup()
import requests
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.messages.storage.fallback import FallbackStorage
from django.db import connection, transaction
from django.test import RequestFactory
from django.urls import resolve, reverse
from django.utils.html import escape
from django.utils.translation import override
from apps.catalog.admin import ProductImageInline, primary_image_url
from apps.catalog.models import Product, ProductImage, DeskSet, Piece

out = ROOT / 'output/catalog-reference-20261227'
plan = json.loads((out / 'plan.json').read_text(encoding='utf8'))
urls = set()
pages = []
image_count = 0
with transaction.atomic(), override('ar'):
    with connection.cursor() as cursor:
        cursor.execute('SET TRANSACTION READ ONLY')
    products = {p.slug: p for p in Product.objects.filter(
        slug__in=[p['slug'] for p in plan['products']]).prefetch_related('images')}
    inline = ProductImageInline(Product, admin.site)
    for expected in plan['products']:
        product = products[expected['slug']]
        images = list(product.images.all())
        actual = {photo.image.name: photo for photo in images}
        assert product.card_image.name == expected['primary'], product.slug
        primary = [photo for photo in images if photo.is_primary]
        assert len(primary) == 1 and primary[0].image.name == expected['primary'], product.slug
        assert primary_image_url(product) == primary[0].get_url(), product.slug
        for photo in expected['images']:
            item = actual[photo['storage_name']]
            assert item.is_visible, (product.slug, item.pk)
            url = item.get_url()
            assert str(escape(url)) in str(inline.preview(item)), item.pk
            urls.add(url)
            image_count += 1
    print(f'Checked {len(products)} admin product records and {image_count} gallery previews.', flush=True)
    # Render real GET edit forms with an in-memory authorized user; no login/session writes.
    for slug in ['trust-black-set', 'lilac-brown-set', 'velora-desk-pad']:
        product = products[slug]
        model = DeskSet if product.is_full_set else Piece
        url = reverse(f'admin:catalog_{model._meta.model_name}_change', args=[product.pk])
        request = RequestFactory().get(url)
        request.user = get_user_model()(username='readonly-preview-check', is_staff=True, is_superuser=True, is_active=True)
        request.session = {}
        request.LANGUAGE_CODE = 'ar'
        request.resolver_match = resolve(url)
        request._messages = FallbackStorage(request)
        response = admin.site._registry[model].changeform_view(request, str(product.pk))
        response.render()
        assert response.status_code == 200, slug
        html = response.content.decode()
        for item in product.images.all():
            assert str(escape(item.get_url())) in html, (slug, item.pk)
        pages.append(slug)
        print(f'Rendered admin form: {slug}', flush=True)

def check_url(url):
    for attempt in range(3):
        try:
            response = requests.head(url, timeout=25, allow_redirects=True)
            if response.status_code == 200 and response.headers.get('content-type', '').startswith('image/'):
                return None
            failure = {'url': url, 'status': response.status_code}
        except requests.RequestException as error:
            failure = {'url': url, 'error': type(error).__name__}
    return failure

with ThreadPoolExecutor(max_workers=8) as executor:
    failures = [result for result in executor.map(check_url, sorted(urls)) if result]
report = {'products_checked': len(products), 'gallery_previews_checked': image_count,
          'admin_forms_rendered': pages, 'public_images_checked': len(urls), 'failures': failures,
          'database_writes': False}
(out / 'admin-image-verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
print(json.dumps(report, ensure_ascii=False), flush=True)
assert not failures, 'Some image URLs failed; see report.'
