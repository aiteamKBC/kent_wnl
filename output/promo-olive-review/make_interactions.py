from pathlib import Path
s=Path('output/promo-olive-review/verify.py').read_text('utf8').split(" for theme in ['light','dark']:")[0]
s+='''
 page.goto('http://localhost:5173/ar',wait_until='domcontentloaded')
 page.wait_for_selector('.kh-promo-card-photo img')
 skip=page.locator('.kh-promo-skip')
 if skip.count():skip.click()
 card=page.locator('.kh-promo-card');card.scroll_into_view_if_needed()
 page.locator('.kh-promo-card-replay').click()
 page.wait_for_selector('.kh-promo-video-wrap')
 page.locator('.kh-promo-skip').click()
 assert card.is_visible()
 report['replay_and_skip_passed']=True
 def fail(route):
  if route.request.resource_type=='image':route.abort()
  else:route.continue_()
 page.route('**/trust-olive-promo-4834ae7a.webp*',fail)
 page.reload(wait_until='domcontentloaded')
 page.wait_for_function("document.querySelector('.kh-promo-card-photo img')?.complete && document.querySelector('.kh-promo-card-photo img')?.naturalWidth>0 && !document.querySelector('.kh-promo-card-photo img').hasAttribute('data-promo-cutout')")
 report['fallback_passed']=True
 (out/'interactions.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print('Replay, skip, and original-photo fallback passed.',flush=True)
 b.close()
'''
Path('output/promo-olive-review/interactions.py').write_text(s,encoding='utf8')
