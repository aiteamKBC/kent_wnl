"""Upload verified PDF page images, then replace the catalogue's visible pages atomically.

Old catalogue pages are kept hidden for rollback. Product records are never changed.
"""
import hashlib,json,os,sys,threading,unicodedata
import argparse
from pathlib import Path
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor,as_completed
from urllib.parse import quote
import requests
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/catalogue-full-review';BOOK=OUT/'book'
parser=argparse.ArgumentParser()
parser.add_argument('--output')
args=parser.parse_args()
if args.output:
 OUT=Path(args.output);BOOK=OUT/'book'
sys.path.insert(0,str(ROOT/'backend'));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
import django;django.setup()
from django.db import transaction
from django.core.serializers.json import DjangoJSONEncoder
from django.core.files.base import ContentFile
from apps.core.models import Catalogue,CataloguePage
from apps.core.imaging import RENDITION_WIDTHS

manifest=json.loads((BOOK/'manifest.json').read_text('utf8'))
assert manifest['page_count']==42
prefix='catalogue/pages/pdf-'+manifest['source_sha256'][:12]+'/'
titles={1:'الغلاف',2:'عن كنت',3:'فهرس الأطقم',4:'فهرس الأطقم',5:'خشب الجوز',6:'مواصفات خشب الجوز',7:'قطع طقم الجوز',8:'تراست',9:'مواصفات تراست',10:'قطع تراست',11:'اختيارات تراست',12:'اختيارات تراست',13:'كارديان',14:'مواصفات كارديان',15:'قطع كارديان',16:'اختيارات كارديان',17:'اختيارات كارديان',18:'لييندا',19:'مواصفات لييندا',20:'قطع لييندا',21:'اختيارات لييندا',22:'أسعار تجهيزات لييندا',23:'ليلك',24:'مواصفات ليلك',25:'قطع ليلك',26:'اختيارات ليلك',27:'لينورا',28:'مواصفات لينورا',29:'قطع لينورا',30:'فلورا',31:'مواصفات فلورا',32:'قطع فلورا',33:'ريفينادو',34:'مواصفات ريفينادو',35:'قطع ريفينادو',36:'لمستك الشخصية',37:'حوامل الاسم',38:'قطع متنوعة',39:'الكريستال والهدايا',40:'مجموعة الكريستال',41:'مجموعة الكريستال',42:'للطلب والاستفسار'}
text_source=BOOK/'pdf-text.json'
if not text_source.exists():text_source=ROOT/'output/catalogue-price-audit/pdf-text.json'
texts=json.loads(text_source.read_text('utf8'))
assets={}
for row in manifest['pages']:
 name=prefix+row['file'];raw=(BOOK/row['file']).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==row['sha256']
 assets[name]=raw
 instance=CataloguePage(image=name)
 for size in ('card','large','zoom'):
  remote=getattr(instance,'image_'+size).name.replace('\\','/')
  im=Image.open(BytesIO(raw));im.thumbnail((RENDITION_WIDTHS[size],100000))
  stream=BytesIO();im.save(stream,'WEBP',quality=90,method=3)
  assets[remote]=stream.getvalue()
storage=CataloguePage._meta.get_field('image').storage
checkpoint=OUT/'book-uploaded.jsonl'
done={r['name']:r['sha256'] for r in map(json.loads,checkpoint.read_text('utf8').splitlines())} if checkpoint.exists() else {}
state=threading.local();lock=threading.Lock()
def upload(item):
 name,raw=item;digest=hashlib.sha256(raw).hexdigest()
 if done.get(name)==digest:return
 if hasattr(storage,'base_url'):
  if not hasattr(state,'session'):
   state.session=requests.Session();state.session.headers['apikey']=storage.key
   if not storage.key.startswith('sb_secret_'):state.session.headers['Authorization']='Bearer '+storage.key
  key=quote(storage.bucket,safe='')+'/'+quote(name,safe='/')
  response=state.session.post(storage.base_url+'/storage/v1/object/'+key,data=raw,headers={'Content-Type':'image/webp','x-upsert':'false'},timeout=(20,120))
  assert response.status_code in (200,201,400,409),response.status_code
  response=state.session.get(storage.url(name),timeout=90);response.raise_for_status();stored=response.content
 else:
  if not storage.exists(name):assert storage.save(name,ContentFile(raw))==name
  with storage.open(name,'rb') as f:stored=f.read()
 assert hashlib.sha256(stored).hexdigest()==digest
 with lock:
  with checkpoint.open('a',encoding='utf8') as f:f.write(json.dumps({'name':name,'sha256':digest})+'\n')
with ThreadPoolExecutor(max_workers=8) as pool:
 futures=[pool.submit(upload,item) for item in assets.items()]
 for i,future in enumerate(as_completed(futures),1):
  future.result()
  if i%20==0:print('Uploaded and verified',i,'/',len(assets),flush=True)

with transaction.atomic():
 catalogue=Catalogue.objects.select_for_update().get(pk=1)
 old=list(CataloguePage.objects.select_for_update().values())
 (OUT/'book-database-before.json').write_text(json.dumps({'catalogue':list(Catalogue.objects.values()),'pages':old},ensure_ascii=False,indent=2,cls=DjangoJSONEncoder),'utf8')
 # Keep every previous page record. This switches only the catalogue presentation.
 CataloguePage.objects.filter(is_visible=True).update(is_visible=False)
 current={p.image.name:p for p in CataloguePage.objects.filter(image__startswith=prefix)}
 for row in manifest['pages']:
  n=row['number'];name=prefix+row['file'];text=unicodedata.normalize('NFKC',texts[n-1]['text']).replace('\x00','')
  data={'title':titles[n],'title_ar':titles[n],'title_en':f"Page {n}",'subtitle':text,'subtitle_ar':text,'subtitle_en':text,'image':name,'order':n,'is_visible':True,'product_id':None}
  if name in current:CataloguePage.objects.filter(pk=current[name].pk).rewrite(False).update(**data)
  else:CataloguePage.objects.bulk_create([CataloguePage(**data)])
 Catalogue.objects.filter(pk=1).update(is_visible=True,cover_image=prefix+'page-01.webp')
 assert CataloguePage.objects.filter(is_visible=True).count()==42
 assert list(CataloguePage.objects.filter(is_visible=True).values_list('image',flat=True))==[prefix+r['file'] for r in manifest['pages']]
(OUT/'book-installed.json').write_text(json.dumps({'source_sha256':manifest['source_sha256'],'page_count':42,'storage_prefix':prefix,'verified_assets':len(assets)},indent=2),'utf8')
print('Installed 42 exact PDF pages. Previous catalogue pages preserved.',flush=True)
