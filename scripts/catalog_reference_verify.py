"""Read-only verification of the published catalog through real API serializers/views."""
import json
import os
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/catalog-reference-20261227'
sys.path.insert(0,str(ROOT/'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django
django.setup()
from django.db import connection,transaction
from django.utils.translation import override
from rest_framework.test import APIRequestFactory
from apps.catalog.models import Product,ProductImage,CrystalProduct,CrystalImage
from apps.catalog.views import ProductDetailView,ProductListView
from catalog_reference_apply import export,normalized

plan=json.loads((OUT/'plan.json').read_text(encoding='utf8'))
before=json.loads((OUT/'database-before-full.json').read_text(encoding='utf8'))
results=[]
factory=APIRequestFactory()
with transaction.atomic(),override('ar'):
    with connection.cursor() as c:c.execute('SET TRANSACTION READ ONLY')
    after=normalized(export())
    for key in ['CrystalProduct','CrystalImage']:
        assert after[key]==before[key],key
    protected=set(plan['protected_product_ids'])
    assert [p for p in before['Product'] if p['id'] in protected]==[p for p in after['Product'] if p['id'] in protected]
    active=Product.objects.active()
    assert set(p['slug'] for p in plan['products'])<=set(active.values_list('slug',flat=True))
    assert not active.filter(pk__in=plan['archive_product_ids']).exists()
    for p in plan['products']:
        if not p['is_full_set'] and p['existing_id']:continue
        response=ProductDetailView.as_view()(factory.get('/api/products/'+p['slug']+'/'),slug=p['slug'])
        assert response.status_code==200,(p['slug'],response.status_code)
        data=response.data
        assert data['image'] and 'reference-20261227' in data['image']['original'],p['slug']
        if p['is_full_set']:
            actual=[c['slug'] for c in data['components']]
            assert set(actual)==set(plan['components'][p['slug']]),p['slug']
            assert sum(c['quantity'] for c in data['components'])==p['piece_count']
            assert all(c['image'] for c in data['components']),p['slug']
            assert {r['slug'] for r in data['related']}>=set(p['related'])
        if p['slug']=='trust-black-set':
            assert data['model_3d']
            assert all(c['model_3d'] for c in data['components'])
        results.append({'slug':p['slug'],'status':response.status_code,'components':len(data.get('components',[]))})
    response=ProductListView.as_view()(factory.get('/api/products/',{'type':'full-sets','page_size':48}))
    assert response.status_code==200 and response.data['count']==len(plan['components'])
    grouped=ProductListView.as_view()(factory.get('/api/products/',{'type':'full-sets','group_colors':1,'page_size':48}))
    assert grouped.status_code==200
report={'detail_checks':results,'active_sets':response.data['count'],'grouped_sets':grouped.data['count'],
        'crystals_unchanged':True,'trust_black_3d_preserved':True,'archived_products':len(plan['archive_product_ids'])}
(OUT/'api-verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({k:v for k,v in report.items() if k!='detail_checks'}))
