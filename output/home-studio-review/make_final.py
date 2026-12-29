from pathlib import Path
s=Path('output/home-studio-review/interactions.py').read_text('utf8').split(' for n in range(4):')[0]
s=s[:s.index(" page.goto('http://localhost:5173/ar'")]
s+='''
 for theme in ['light','dark']:
  page.add_init_script(f"localStorage.setItem('kent-theme','{theme}')")
  page.goto('http://localhost:5173/ar',wait_until='domcontentloaded')
  page.wait_for_selector('.kh-set-media img')
  page.evaluate('document.fonts.ready')
  for width in [1440,390,768]:
   page.set_viewport_size({'width':width,'height':1000})
   for section in page.locator('[data-home-section]').all():
    section.scroll_into_view_if_needed()
   page.locator('[data-home-section=categories]').scroll_into_view_if_needed()
   page.wait_for_function("[...document.querySelectorAll('[data-home-section=categories] img,[data-home-section=pieces] img,[data-home-section=sets] img')].every(i=>i.complete&&i.naturalWidth>0)",timeout=60000)
   page.wait_for_timeout(300)
   if width==1440:
    for key in ['sets','categories','pieces','crystal']:
     page.locator(f'[data-home-section="{key}"]').screenshot(path=str(out/f'final-{key}-{theme}.png'))
   page.evaluate('window.scrollTo(0,0)')
   if width!=768:
    page.screenshot(path=str(out/f'final-{width}-{theme}.png'),full_page=True)
   report['views'].append({'width':width,'theme':theme,'all_target_images_loaded':True})
   print('Final',width,theme,flush=True)
 (out/'final.json').write_text(json.dumps(report,indent=2),encoding='utf8');b.close()
'''
Path('output/home-studio-review/final_screens.py').write_text(s,encoding='utf8')
