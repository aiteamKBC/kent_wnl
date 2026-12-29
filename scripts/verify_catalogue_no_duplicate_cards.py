import json,re
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
OUT=Path(__file__).resolve().parents[1]/'output/catalogue-full-review'
with sync_playwright() as p:
 b=p.chromium.launch();page=b.new_page(viewport={'width':1400,'height':1000})
 page.goto('http://localhost:5173/en/sets',wait_until='domcontentloaded')
 expect(page.locator('article.kset-card')).to_have_count(6,timeout=90000)
 expect(page.locator('.kset-page-status')).to_contain_text('8 sets')
 slugs=page.locator('.kset-title a').evaluate_all('(nodes)=>nodes.map(n=>new URL(n.href).pathname.split("/").pop())')
 page.get_by_role('button',name='Next',exact=True).click()
 expect(page.locator('article.kset-card')).to_have_count(2,timeout=60000)
 slugs+=page.locator('.kset-title a').evaluate_all('(nodes)=>nodes.map(n=>new URL(n.href).pathname.split("/").pop())')
 assert len(slugs)==len(set(slugs))==8
 assert sum(s.startswith('leyenda') for s in slugs)==1
 assert sum(s.startswith('lilac') for s in slugs)==1
 page.screenshot(path=str(OUT/'sets-without-duplicates.png'),full_page=True)
 page.locator('.kset-title a').filter(has_text=re.compile('Leyenda',re.I)).click()
 group=page.get_by_role('group',name='Set configuration')
 expect(group).to_be_visible(timeout=60000)
 assert group.get_by_role('button').count()==3
 b.close()
(OUT/'duplicate-browser-verification.json').write_text(json.dumps({'eight_unique_set_cards':slugs,'leyenda_configuration_choices':3},indent=2),'utf8')
print('Eight distinct cards across both pages; Leyenda retains three configurations.')
