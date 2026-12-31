import json,time
from pathlib import Path
import requests
out=Path('output/tryon-live')
start=time.monotonic()
with (out/'diagnostic-desk.jpg').open('rb') as photo:
    r=requests.post('http://127.0.0.1:8000/api/try-on/?lang=en',files={'photo':('diagnostic-desk.jpg',photo,'image/jpeg')},data={'product':'linora-set','desk_width_cm':160,'corners':json.dumps([[.2,.75],[.8,.75],[.7,.45],[.3,.45]])},timeout=360)
print('HTTP',r.status_code,'seconds',round(time.monotonic()-start,1),flush=True)
r.raise_for_status()
data=r.json()
print(json.dumps(data),flush=True)
(out/'api-result.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
assert data['status']=='done'
image=requests.get('http://127.0.0.1:8000'+data['image'],timeout=60)
image.raise_for_status()
(out/'api-result.jpg').write_bytes(image.content)
print('Result image downloaded',len(image.content),flush=True)
