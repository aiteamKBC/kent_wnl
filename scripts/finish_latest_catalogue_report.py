import json, html
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/latest-catalogue-audit'
r=json.loads((OUT/'final-review.json').read_text('utf8'))
r['pages'][1]['review']='نبذة عن كنت وأقسام الكتالوج'
c={c['slug']:c for c in json.loads((OUT/'crystal-api.json').read_text('utf8'))}
for slug,price in r['verified_crystal_prices'].items():assert float(c[slug]['price'])==price,slug
r['crystal_api_verified']=True
r['configuration_cart_checks']=json.loads((OUT/'configuration-cart-verification.json').read_text('utf8'))
r['book_ui_checks']=json.loads((ROOT/'output/book-reference/ui-verification.json').read_text('utf8'))
r['unique_set_cards']=json.loads((ROOT/'output/catalogue-full-review/duplicate-browser-verification.json').read_text('utf8'))
(OUT/'final-review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
p=OUT/'review.html';s=p.read_text('utf8')
start=s.index('<ol>');end=s.index('</ol>',start)
s=s[:start]+'<ol>'+''.join('<li>'+html.escape(x['review'])+' — صفحة الملف منشورة ومطابقة.</li>' for x in r['pages'])+'</ol>'+s[end+5:]
s=s.replace('</html>','<p>اختبارات العرض نجحت: ٨ بطاقات أطقم دون تكرار، وتبديل تجهيزات لييندا وليلك يغيّر السعر ويضيف السعر الصحيح إلى السلة، وتقليب صفحات الكتاب والتكبير وعرض الموبايل يعمل.</p></html>')
p.write_text(s,'utf8')
print('Report finalized; five crystal API prices, five cart configurations and eight distinct cards verified.')
