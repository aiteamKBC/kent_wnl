"""Keep only the published catalog in classification artifacts; never write to the database."""
def published_catalog(data):
    groups = {x['id'] for x in data['Collection'] if x['is_active'] and not x['is_archived']}
    data['Product'] = [x for x in data['Product'] if x['is_active'] and not x['is_archived'] and x['collection_id'] in groups]
    ids = {x['id'] for x in data['Product']}
    data['CrystalProduct'] = [x for x in data['CrystalProduct'] if x['is_active']]
    data['SetComponent'] = [x for x in data['SetComponent'] if x['set_id'] in ids and x['piece_id'] in ids]
    data['ProductFinishes'] = [x for x in data['ProductFinishes'] if x['product_id'] in ids]
    used_groups = {x['collection_id'] for x in data['Product']}
    used_types = {x['product_type_id'] for x in data['Product']}
    used_finishes = {x['finish_id'] for x in data['ProductFinishes']} | {x['finish_id'] for x in data['SetComponent']} | {x['default_finish_id'] for x in data['Product']}
    for key, used in [('Collection', used_groups), ('ProductType', used_types), ('Finish', used_finishes)]:
        data[key] = [x for x in data[key] if x['id'] in used]
    return data
