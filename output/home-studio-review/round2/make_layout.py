from pathlib import Path
s=Path('output/home-studio-review/round2/verify.py').read_text('utf8').split(" for theme in ['light','dark']:")[0]
s+='''
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded')
 page.wait_for_selector('.kh-categories img')
 page.locator('#home-sets').scroll_into_view_if_needed()
 print(page.locator('.kh-set-media,.kh-piece-media').evaluate_all('(els)=>els.map(e=>({w:e.offsetWidth,h:e.offsetHeight,aspect:getComputedStyle(e).aspectRatio,min:getComputedStyle(e).minHeight,align:getComputedStyle(e).alignSelf,imgHeight:getComputedStyle(e.querySelector("img")).height}))'),flush=True)
 print(page.locator('.kh-categories').inner_text(),flush=True)
 b.close()
'''
Path('output/home-studio-review/round2/layout.py').write_text(s,encoding='utf8')
