"""Transactional, reversible catalog refresh. Defaults to rollback; --apply commits.

Never deletes products, old image records, or stored files. Uploads must be verified first.
Existing commercial settings and 3D models are explicitly checked after the update.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/catalog-reference-20261227'
sys.path.insert(0,str(ROOT/'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django
django.setup()
from django.db import transaction
from django.core.serializers.json import DjangoJSONEncoder
from apps.catalog.models import Collection,Finish,Product,ProductImage,SetComponent,CrystalProduct,CrystalImage
from apps.core.models import CataloguePage,CataloguePhoto

def rows(model):
    qs=getattr(model,'all_objects',model.objects).order_by('pk')
    if hasattr(qs,'rewrite'):qs=qs.rewrite(False)
    return list(qs.values(*[f.name for f in model._meta.concrete_fields]))

def export():
    return {m.__name__:rows(m) for m in [Collection,Finish,Product,ProductImage,SetComponent,CrystalProduct,CrystalImage,Product.finishes.through,Product.related_products.through,CataloguePage,CataloguePhoto]}

def normalized(value):
    return json.loads(json.dumps(value,cls=DjangoJSONEncoder))

def translated(field,ar,en):
    return {field:ar,field+'_ar':ar,field+'_en':en}

def run(commit=False):
    plan=json.loads((OUT/'plan.json').read_text(encoding='utf8'))
    baseline=json.loads((OUT/'database-before-full.json').read_text(encoding='utf8'))
    assets=json.loads((OUT/'assets.json').read_text(encoding='utf8'))
    uploaded={r['name']:r['sha256'] for r in map(json.loads,(OUT/'uploaded.jsonl').read_text().splitlines())}
    assert all(uploaded.get(n)==a['sha256'] for n,a in assets.items()),'Unverified assets'
    protected=set(plan['protected_product_ids'])
    expected={p['slug']:p for p in plan['products']}
    with transaction.atomic():
        # Lock affected tables while checking the original snapshot for concurrent edits.
        for model in [Collection,Finish,Product,ProductImage,SetComponent,CataloguePage,CataloguePhoto]:
            list(getattr(model,'all_objects',model.objects).select_for_update().values_list('pk',flat=True))
        before=export()
        for key,value in before.items():
            assert normalized(value)==baseline[key],f'{key} changed since backup; re-review before importing'
        backup=OUT/'database-immediately-before.json'
        if not backup.exists():backup.write_text(json.dumps(before,ensure_ascii=False,indent=2,cls=DjangoJSONEncoder),encoding='utf8')
        collection_ids={c['slug']:c['id'] for c in before['Collection']}
        families={'trust':'trust','silver':'trust','trust-black':'trust','trust-brown':'trust',
                  'doba':'doba','green':'doba','silver-v2':'doba',
                  'lilac':'lilac','lilac-brown':'lilac','lilac-clock':'lilac-clock','lilac-brown-clock':'lilac-clock',
                  'leyenda':'leyenda-oval','leyenda-black':'leyenda-oval','leyenda-brown':'leyenda-oval','leyenda-brown-oval':'leyenda-oval',
                  'leyenda-black-crystal':'leyenda-crystal','leyenda-brown-crystal':'leyenda-crystal'}
        for c in plan['collections']:
            primary=c.get('primary') or next(p['primary'] for p in plan['products'] if p['collection']==c['slug'] and (p['is_full_set'] or c['slug']=='reference-accessories'))
            data={**translated('name',c['name_ar'],c['name_en']),'cover_image':primary,'hero_image':primary,
                  'color_family':families.get(c['slug'],''),'is_active':True,'is_archived':False,'order':c['group']}
            if c['slug'] in collection_ids:
                Collection.all_objects.filter(pk=collection_ids[c['slug']]).rewrite(False).update(**data)
            else:
                obj=Collection(slug=c['slug'],**data);Collection.all_objects.bulk_create([obj]);collection_ids[c['slug']]=obj.pk
        # Explicit accessory colors, without changing any existing finish or crystal swatch.
        extra_finishes={}
        for slug,ar,en,hexcolor in [('reference-gold','ذهبي','Gold','#B59A52'),('reference-handmade-brown','بني','Brown','#67452D')]:
            obj=Finish(slug=slug,**translated('name',ar,en),swatch_hex=hexcolor)
            Finish.objects.bulk_create([obj]);extra_finishes[slug]=obj.pk
        product_ids={p['slug']:p['id'] for p in before['Product']}
        image_rows=[]
        for p in plan['products']:
            finish=p['finish']
            if p['slug']=='handmade-gold-nameplate':finish=extra_finishes['reference-gold']
            if p['slug']=='handmade-brown-nameplate':finish=extra_finishes['reference-handmade-brown']
            data={**translated('name',p['name_ar'],p['name_en']), 'collection_id':collection_ids[p['collection']],
                  'product_type_id':p['product_type'],'default_finish_id':finish,'card_image':p['primary'],
                  'is_full_set':p['is_full_set'],'is_active':True,'is_archived':False,'order':min(p['groups'])*100,
                  'seo_title':'','seo_title_ar':'','seo_title_en':''}
            if p['is_full_set']:
                count=p['piece_count']
                data.update(piece_count=count,card_title=p['card_title'],
                            **translated('subtitle',f'{count} قطعة',f'{count} pieces'))
            if p['dimensions']:
                data.update(dict(zip(['length_cm','width_cm','height_cm'],p['dimensions'])))
                data.update(translated('dimensions','',''))
            previous=next((x for x in before['Product'] if x['slug']==p['slug']),None)
            if p['is_full_set']:
                # Keep existing prose/material detail, updating stale component counts only.
                for field in ['short_description','description']:
                    for lang in ['', '_ar', '_en']:
                        value=(previous or {}).get(field+lang) or ''
                        if value:
                            value=re.sub(r'(?:إحدى عشرة|اثنتي عشرة|اثنتا عشرة|أربع عشرة|ثلاث عشرة|\d+) قطعة',f"{p['piece_count']} قطعة",value)
                            value=value.replace('عشر قطع',f"{p['piece_count']} قطعة")
                            value=re.sub(r'\b(?:ten|eleven|twelve|thirteen|fourteen|\d+)[ -](?:pieces?|piece)',f"{p['piece_count']} pieces",value,flags=re.I)
                            data[field+lang]=value
                if not previous:
                    data.update(translated('short_description',p['name_ar'],p['name_en']))
            provenance='[REFERENCE 2026-12-27] Folders '+','.join(map(str,p['groups']))+'. '+p.get('note','')
            data['internal_notes']=((previous['internal_notes']+'\n') if previous and previous['internal_notes'] else '')+provenance
            if p['slug'] in product_ids:
                pid=product_ids[p['slug']];assert pid not in protected
                Product.all_objects.filter(pk=pid).rewrite(False).update(**data)
            else:
                obj=Product(slug=p['slug'],**data);Product.all_objects.bulk_create([obj]);pid=obj.pk;product_ids[p['slug']]=pid
            ProductImage.objects.filter(product_id=pid).update(is_visible=False,is_primary=False)
            if finish:
                Product.finishes.through.objects.get_or_create(product_id=pid,finish_id=finish)
            for index,i in enumerate(p['images']):
                dim='With_Dimensions' in i['path'] or 'Zoom' in i['path']
                ar=p['name_ar']+(' — المقاسات' if dim else '')
                en=p['name_en']+(' — dimensions' if dim else '')
                image_rows.append(ProductImage(product_id=pid,finish_id=finish,image=i['storage_name'],
                    **translated('alt',ar[:200],en[:200]),order=index,is_primary=index==0,is_visible=True))
        ProductImage.objects.bulk_create(image_rows)
        by_id={p['existing_id']:p for p in plan['products'] if p['existing_id']}
        for page in before['CataloguePage']:
            if page['product'] in by_id:
                primary=by_id[page['product']]['primary']
                CataloguePage.objects.filter(pk=page['id']).update(image=primary)
                CataloguePhoto.objects.filter(page_id=page['id'],image=page['image']).update(image=primary)
        # Replace only composition links of migrated sets; original links are in the backup.
        for slug,pieces in plan['components'].items():
            sid=product_ids[slug]
            SetComponent.objects.filter(set_id=sid).delete()
            SetComponent.objects.bulk_create([SetComponent(set_id=sid,piece_id=product_ids[ps],
                finish_id=expected.get(ps,{}).get('finish'),quantity=2 if ps.endswith('-pens') else 1,order=i)
                for i,ps in enumerate(pieces)])
            Product.all_objects.filter(pk=sid).update(piece_count=expected[slug]['piece_count'])
        for p in plan['products']:
            for sibling in p['related']:
                Product.related_products.through.objects.get_or_create(from_product_id=product_ids[p['slug']],to_product_id=product_ids[sibling])
        Product.all_objects.filter(pk__in=plan['archive_product_ids']).update(is_archived=True,is_active=False)
        active_collections=set(Product.all_objects.filter(is_archived=False,is_active=True).values_list('collection_id',flat=True))
        Collection.all_objects.exclude(pk__in=active_collections).update(is_archived=True,is_active=False)
        after=export()
        for key in ['CrystalProduct','CrystalImage']:
            assert before[key]==after[key],key
        protected_before=[p for p in before['Product'] if p['id'] in protected]
        assert protected_before==[p for p in after['Product'] if p['id'] in protected]
        assert [i for i in before['ProductImage'] if i['product'] in protected]==[i for i in after['ProductImage'] if i['product'] in protected]
        keep=['model_3d','model_material','code','price_egp','compare_at_price','show_price','is_purchasable','track_stock','stock_quantity','is_personalizable','materials','materials_ar','materials_en','care','care_ar','care_en']
        byid={p['id']:p for p in after['Product']}
        for p in before['Product']:
            assert all(p[k]==byid[p['id']][k] for k in keep),(p['slug'],'protected business field changed')
        for p in plan['products']:
            pid=product_ids[p['slug']]
            visible=[i for i in after['ProductImage'] if i['product']==pid and i['is_visible']]
            assert len(visible)==len(p['images']) and sum(i['is_primary'] for i in visible)==1
        if not commit:transaction.set_rollback(True)
        filename='database-after.json' if commit else 'dry-run-result.json'
        (OUT/filename).write_text(json.dumps(after,ensure_ascii=False,indent=2,cls=DjangoJSONEncoder),encoding='utf8')
    print('COMMITTED' if commit else 'ROLLED BACK',len(plan['products']),'products;',len(image_rows),'images; crystals, commercial settings and 3D preserved.')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true')
    run(parser.parse_args().apply)
