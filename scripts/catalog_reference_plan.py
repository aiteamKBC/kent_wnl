"""Build a reviewable catalog import plan from the final local reference; no DB writes."""
import json
import re
from pathlib import Path
from catalog_reference_dimensions import DIMS

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/catalog-reference-20261227'
SOURCE=Path(r'G:\Downloads\New folder\All Product')
snapshot=json.loads((OUT/'database-before-full.json').read_text(encoding='utf8'))
inventory=json.loads((OUT/'inventory.json').read_text(encoding='utf8'))
old={p['slug']:p for p in snapshot['Product']}
oldcollections={c['slug']:c for c in snapshot['Collection']}
# folder: piece collection, set collection, finish, Arabic collection name, Latin name
SETS={
1:('velora','velora',16,'فيلورا بني','Velora'),
2:('lilac-brown','lilac-brown',20,'ليلك بني','Lilac Brown'),
3:('lilac','lilac',18,'ليلك أسود','Lilac Black'),
4:('trust-black','trust-black',9,'تراست أسود','Trust Black'),
5:('silver','silver',8,'تراست سيلفر','Trust Silver'),
6:('trust','trust',7,'تراست زيتي','Trust Olive'),
7:('trust-brown','trust-brown',10,'تراست بني','Trust Brown'),
10:('doba','doba',13,'دوبا أسود','Doba Black'),
11:('lilac-brown','lilac-brown-clock',20,'ليلك بني بساعة','Lilac Brown Clock'),
19:('green','green',12,'جرين','Green'),20:('silver-v2','silver-v2',14,'سيلفر','Silver'),
21:('lilac','lilac-clock',18,'ليلك أسود بساعة','Lilac Black Clock'),
22:('leyenda-brown','leyenda-brown-oval',23,'لييندا بني بنيم تاج بيضاوي','Leyenda Brown Oval'),
23:('leyenda-brown','leyenda-brown-nameplate',23,'لييندا بني بحامل اسم','Leyenda Brown Nameplate'),
24:('leyenda','leyenda',19,'لييندا خشبي بنيم تاج بيضاوي','Leyenda Wood'),
25:('leyenda-black','leyenda-black',22,'لييندا أسود بنيم تاج','Leyenda Black'),
26:('leyenda-black','leyenda-black-crystal',22,'لييندا أسود بستاند كريستال','Leyenda Black Crystal'),
27:('leyenda-brown','leyenda-brown-crystal',23,'لييندا بني بستاند كريستال','Leyenda Brown Crystal'),
44:('cardian-bino','cardian-bino',15,'كارديان بينو بني','Cardian Bino'),
45:('quadrad','quadrad',21,'كوادرادا خشبي','Quadrada'),
46:('refinado','refinado',11,'ريفينادو أسود','Refinado'),
47:('leyenda-brown','leyenda-brown-base',23,'لييندا بني بالقلمين','Leyenda Brown'),
}
# Standalone photographs enrich the same physical piece used in a set.
SINGLES={8:('doba-note-holder','doba',13),9:('cardian-bino-note-holder','cardian-bino',15),
12:('marron-serving-box','reference-accessories',28),
13:('handmade-gold-nameplate','reference-accessories',None),
14:('cardian-bino-tissue-box','cardian-bino',15),15:('cardian-bino-nameplate','cardian-bino',15),
16:('handmade-brown-nameplate','reference-accessories',None),
17:('leyenda-black-nameplate','leyenda-black',22),18:('leyenda-oval-nameplate','leyenda',19),
38:('cardian-bino-tissue-box','cardian-bino',15),39:('cardian-bino-nameplate','cardian-bino',15),
40:('doba-tissue-box','doba',13),41:('doba-nameplate','doba',13),
42:('quadrad-tissue-box','quadrad',21),43:('quadrad-nameplate','quadrad',21)}
LABELS={
'desk-pad':('قاعدة مكتب','Desk pad',2),'name-holder':('حامل اسم','Nameplate',3),
'file-holder':('حامل ملفات','File holder',5),'phone-holder':('حامل موبايل','Phone stand',7),
'two-tier-tray':('صينية أوراق بدورين','Two-tier document tray',5),
'tissue-box':('علبة مناديل','Tissue box',6),'coaster-set':('طقم كوستر بحامل','Coaster set',7),
'pen-cup':('حامل أقلام','Pen cup',4),'memo-holder':('حامل ورق ملاحظات','Memo holder',7),
'letter-opener':('فتاحة خطابات','Letter opener',7),'card-box':('علبة بغطاء','Covered box',6),
'calendar-holder':('حامل نتيجة','Calendar holder',7),'letter-holder':('حامل خطابات','Letter holder',7),
'pen-stand':('قاعدة أقلام','Pen stand',4),'pens':('قلم مكتب','Desk pen',4)}
COMMON={'name-holder':'nameplate','phone-holder':'phone-stand','two-tier-tray':'document-tray',
        'pen-cup':'pen-holder','calendar-holder':'note-holder','file-holder':'letter-holder'}
products={};collections={};components={};ignored=[];group_products={}

def token(path):
    return re.sub(r'-\d+$','',re.sub(r'^\d+-','',Path(path).stem))

def piece_slug(n,t,prefix):
    suffix=COMMON.get(t,t)
    if t=='card-box' and prefix in {'trust','silver','trust-black','trust-brown','doba','cardian-bino','leyenda','leyenda-black','leyenda-brown','lilac','lilac-brown'}:suffix='stamp-box'
    if prefix in {'lilac','lilac-brown'}:
        if t=='memo-holder':suffix='card-box'
        if t=='letter-holder':suffix='letter-holder-clock' if n in (11,21) else 'pen-stand'
    if prefix.startswith('leyenda'):
        if t=='memo-holder':suffix='note-holder'
        if t=='coaster-set':suffix='memo-holder'
    if prefix=='trust-brown' and t=='calendar-holder':suffix='card-tray'
    if prefix=='quadrad':suffix={'two-tier-tray':'double-tray','calendar-holder':'document-tray'}.get(t,suffix)
    if prefix=='refinado':suffix={'calendar-holder':'desk-organizer','letter-holder':'card-holder'}.get(t,suffix)
    if n==22 and t=='name-holder':suffix='oval-nameplate'
    return prefix+'-'+suffix

def add(slug,collection,finish,name,en,ptype,images,n,t,is_set=False):
    p=products.setdefault(slug,{'slug':slug,'existing_id':old.get(slug,{}).get('id'),
        'collection':collection,'finish':finish,'name_ar':name,'name_en':en,'product_type':ptype,
        'is_full_set':is_set,'images':[],'groups':[],'dimensions':None,'related':[]})
    if n not in p['groups']:p['groups'].append(n)
    p['images']+=images
    if t in DIMS.get(n,{}):p['dimensions']=DIMS[n][t]
    return p

for g in inventory:
    n=g['number']
    if g['excluded_crystal']:continue
    if n in SETS:
        prefix,col,finish,label,latin=SETS[n]
        collections[col]={'slug':col,'name_ar':label,'name_en':latin,'group':n}
        full=[i for i in g['images'] if '01_Full_Set' in i['path']]
        slug='leyenda-brown-set' if n==47 else col+'-set'
        p=add(slug,col,finish,'طقم مكتب '+label,latin+' desk set',1,full,n,'set',True)
        p['card_title']=latin
        components[slug]=[]
        types={}
        for i in g['images']:
            if i in full:continue
            types.setdefault(token(i['path']),[]).append(i)
        for t,images in types.items():
            if t in {'clock','crystal-stand'}:
                ignored += [i['path'] for i in images]
                # Existing crystal products and photographs remain byte-for-byte unchanged.
                if t=='crystal-stand':components[slug].append('leyenda-black-crystal-stand')
                continue
            assert t in LABELS,(n,t)
            ps=piece_slug(n,t,prefix)
            ar,en,pt=LABELS[t]
            if n in (11,21) and t=='letter-holder':ar+=' بساعة';en+=' with clock'
            base_label=SETS[{11:2,21:3,22:47,23:47,25:25,26:25,27:47}.get(n,n)][3]
            add(ps,prefix,finish,ar+' '+base_label,en+' — '+prefix,pt,images,n,t)
            components[slug].append(ps)
        if n==24:components[slug].append('leyenda-oval-nameplate')
        # Trust: import only the supplied 11 pieces, as confirmed by the owner.
        p['piece_count']=sum(2 if s.endswith('-pens') else 1 for s in components[slug])
        if n in (4,5,6):p['note']='Owner confirmed: import 11 supplied pieces; missing piece will be supplied later.'
        group_products[n]=slug
    else:
        slug,col,finish=SINGLES[n]
        name=g['folder'].split(' - ',1)[1]
        ptype=6 if n in (12,14,38,40,42) else 7 if n in (8,9) else 3
        add(slug,col,finish,name,slug.replace('-',' ').title(),ptype,g['images'],n,'product')
        group_products[n]=slug

collections['reference-accessories']={'slug':'reference-accessories','name_ar':'إكسسوارات المكتب','name_en':'Desk accessories','group':12}
# Group 25 includes both authorized full-set configurations; retain both photographs.
# Related sets are editable in the existing admin and exposed as configuration choices.
for family in [[2,11],[3,21],[22,23,27,47],[25,26]]:
    for n in family:products[group_products[n]]['related']=[group_products[k] for k in family if k!=n]
for p in products.values():
    seen=set();imgs=[]
    def rank(i):
        path=Path(i['path']);stem=path.stem
        clean='Without_Dimensions' in i['path']
        full='Full_Set' in i['path']
        # Prefer the complete primary shot, then alternate clean images, then measurements.
        return (0 if full else 1 if clean else 2, bool(re.search(r'-\d+$',stem)),i['path'])
    for i in sorted(p['images'],key=rank):
        if i['sha256'] in seen:continue
        seen.add(i['sha256']);imgs.append(i)
    p['images']=imgs
    assert imgs,p['slug']
    for i in imgs:i['storage_name']='products/reference-20261227/'+i['sha256'][:32]+'.jpg'
    p['primary']=imgs[0]['storage_name']

# Shared brown pieces keep their color family; the pen-only set has its own configuration.
collections['leyenda-brown']={'slug':'leyenda-brown','name_ar':'لييندا بني','name_en':'Leyenda Brown',
    'group':47,'primary':products['leyenda-brown-set']['primary']}

protected=[p['id'] for p in snapshot['Product'] if 'crystal' in p['slug'] or 'كريستال' in (p['name_ar'] or '') or p['slug']=='trust-brown-desk-clock']
assert not set(protected)&{p['existing_id'] for p in products.values()}
archive=[p['id'] for p in snapshot['Product'] if p['slug'] not in products and p['id'] not in protected and not p['is_archived']]
plan={'source':str(SOURCE),'products':list(products.values()),'collections':list(collections.values()),
      'components':components,'groups':group_products,'protected_product_ids':protected,
      'archive_product_ids':archive,'excluded_crystal_images':ignored}
(OUT/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf8')
print({'products':len(products),'sets':len(components),'new':sum(not p['existing_id'] for p in products.values()),
       'images':sum(len(p['images']) for p in products.values()),'archive':len(archive),'protected':protected})
