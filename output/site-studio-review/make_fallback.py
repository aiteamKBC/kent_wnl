from pathlib import Path
s=Path('output/site-studio-review/check_media_styles.py').read_text('utf8').split(" page.goto(")[0]
s+='''
 blocked=[]
 def fail(route):
  if route.request.resource_type=='image':blocked.append(route.request.url);route.abort()
  else:route.continue_()
 page.route('**/src/assets/home-studio/**',fail)
 page.goto('http://localhost:5173/ar/sets',wait_until='domcontentloaded')
 page.wait_for_selector('.kset-media img')
 page.wait_for_function("document.querySelectorAll('.kset-media img').length>=3 && [...document.querySelectorAll('.kset-media img')].slice(0,3).every(i=>!i.hasAttribute('data-studio-cutout')&&i.complete&&i.naturalWidth>0)",timeout=60000)
 assert blocked
 assert len(blocked)==len(set(blocked)),blocked
 report['fallback_passed']=True;report['blocked_derivative_requests']=len(blocked)
 (out/'fallback.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print('Shared renderer fallback passed, no repeated derivative requests.',flush=True)
 b.close()
'''
Path('output/site-studio-review/fallback_check.py').write_text(s,encoding='utf8')
