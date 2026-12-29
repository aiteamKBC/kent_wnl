from pathlib import Path
p=Path('output/home-studio-review/final_screens.py');s=p.read_text('utf8');s=s.replace("out=ROOT/'output/home-studio-review'", "out=ROOT/'output/home-studio-review/round2'")
s=s.replace('for width in [1440,390,768]:','for width in [1440,390,320,375,430,768,1024,1280,1920]:')
s=s.replace('if width!=768:', 'if width in [1440,390]:')
s=s.replace("report['views'].append({'width':width,'theme':theme,'all_target_images_loaded':True})", """metrics=page.evaluate('''()=>({overflow:document.documentElement.scrollWidth>innerWidth,images:[...document.querySelectorAll('[data-home-section=sets] img,[data-home-section=categories] img,[data-home-section=pieces] img')].map(i=>({src:i.currentSrc,cutout:i.dataset.homeCutout,fit:getComputedStyle(i).objectFit,position:getComputedStyle(i).objectPosition,transform:getComputedStyle(i).transform,complete:i.complete&&i.naturalWidth>0})),cards:[...document.querySelectorAll('.kh-set,.kh-piece')].map(c=>({width:c.offsetWidth,height:c.offsetHeight}))})''')
   assert not metrics['overflow'], metrics
   assert len(metrics['images'])==12 and all(i['cutout']=='true' and i['fit']=='contain' and i['transform']=='none' and i['complete'] for i in metrics['images']),metrics
   report['views'].append({'width':width,'theme':theme,'all_target_images_loaded':True,**metrics})""")
Path('output/home-studio-review/round2/verify.py').write_text(s,encoding='utf8')
