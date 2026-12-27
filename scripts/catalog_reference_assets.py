"""Prepare and verify immutable source photos and all responsive renditions before import."""
import argparse
import hashlib
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/catalog-reference-20261227'
sys.path.insert(0,str(ROOT/'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django
django.setup()
from PIL import Image,ImageOps
from apps.catalog.models import ProductImage,Product,Collection
from apps.core.imaging import RENDITION_WIDTHS

def prepare():
    plan=json.loads((OUT/'plan.json').read_text(encoding='utf8'))
    sources={i['storage_name']:i for p in plan['products'] for i in p['images']}
    assets={};cache=OUT/'assets';cache.mkdir(exist_ok=True)
    def prepare_one(item):
        name,source=item
        path=Path(plan['source'])/source['path']
        raw=path.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==source['sha256']
        assets[name]={'path':str(path),'sha256':source['sha256'],'bytes':len(raw)}
        instance=ProductImage(image=name)
        with Image.open(BytesIO(raw)) as original:
            original=ImageOps.exif_transpose(original).convert('RGB')
            for size,width in RENDITION_WIDTHS.items():
                remote=getattr(instance,'image_'+size).name.replace('\\','/')
                local=cache/(hashlib.sha256(remote.encode()).hexdigest()+'.webp')
                if not local.exists() or local.stat().st_size<=100:
                    resized=original.copy();resized.thumbnail((width,100000),Image.Resampling.LANCZOS)
                    resized.save(local,'WEBP',quality=82,method=4)
                content=local.read_bytes()
                assert len(content)>100, str(local)
                with Image.open(BytesIO(content)) as check:check.verify()
                assets[remote]={'path':str(local),'sha256':hashlib.sha256(content).hexdigest(),'bytes':len(content)}
        # The imagekit naming algorithm must agree for gallery, card and collection fields.
        for model,field in [(Product,'card_image'),(Collection,'cover_image'),(Collection,'hero_image')]:
            obj=model(**{field:name})
            for size in model.RENDITIONS[field]:
                assert getattr(obj,field+'_'+size).name.replace('\\','/') in assets
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures=[executor.submit(prepare_one,item) for item in sources.items()]
        for idx,future in enumerate(as_completed(futures),1):
            future.result()
            if idx%25==0:print('Prepared',idx,'/',len(sources),flush=True)
    (OUT/'assets.json').write_text(json.dumps(assets,indent=2),encoding='utf8')
    print('Prepared',len(assets),'assets;',sum(a['bytes'] for a in assets.values())//1024//1024,'MiB',flush=True)

def upload():
    import requests
    from urllib.parse import quote
    assets=json.loads((OUT/'assets.json').read_text(encoding='utf8'))
    checkpoint=OUT/'uploaded.jsonl'
    done={json.loads(line)['name']:json.loads(line)['sha256'] for line in checkpoint.read_text().splitlines()} if checkpoint.exists() else {}
    storage=ProductImage._meta.get_field('image').storage
    assert storage.public
    state=threading.local();lock=threading.Lock()
    def work(item):
        name,asset=item
        if done.get(name)==asset['sha256']:return
        raw=Path(asset['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==asset['sha256']
        if not hasattr(state,'session'):
            state.session=requests.Session()
            state.session.headers['apikey']=storage.key
            if not storage.key.startswith('sb_secret_'):state.session.headers['Authorization']='Bearer '+storage.key
        session=state.session
        base=storage.base_url+'/storage/v1/'
        key=quote(storage.bucket,safe='')+'/'+quote(name,safe='/')
        for attempt in range(4):
            try:
                with session.post(base+'object/'+key,data=raw,headers={'Content-Type':'image/webp' if name.endswith('webp') else 'image/jpeg','x-upsert':'false','Cache-Control':'max-age=3600'},timeout=(30,180)) as r:
                    # An interrupted run may already have created this immutable object.
                    # Never overwrite it: accept a duplicate only after the hash check below.
                    if r.status_code not in (200,201,400,409):raise RuntimeError('Upload HTTP '+str(r.status_code))
                with session.get(storage.url(name),timeout=(15,90)) as r:
                    assert r.status_code==200,'Public image HTTP '+str(r.status_code)
                    assert hashlib.sha256(r.content).hexdigest()==asset['sha256'],'Uploaded bytes differ'
                with lock:
                    with checkpoint.open('a',encoding='utf8') as f:f.write(json.dumps({'name':name,'sha256':asset['sha256']})+'\n')
                return
            except Exception:
                if attempt==3:raise
                time.sleep(attempt+1)
    with ThreadPoolExecutor(max_workers=20) as executor:
        futures=[executor.submit(work,i) for i in assets.items()]
        for n,future in enumerate(as_completed(futures),1):
            future.result()
            if n%100==0:print('Verified',n,'/',len(assets),flush=True)
    print('All source photos and renditions verified.',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','upload'])
    globals()[parser.parse_args().action]()
