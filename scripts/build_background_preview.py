"""Standalone background proposals using unchanged catalog photos; no site imports."""
import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/background-proposals'
(OUT / 'photos').mkdir(parents=True, exist_ok=True)
plan = json.loads((ROOT / 'output/catalog-reference-20261227/plan.json').read_text(encoding='utf8'))
bounds = json.loads((ROOT / 'frontend/src/lib/cardSubjectBounds.json').read_text(encoding='utf8'))
products = {item['slug']: item for item in plan['products']}
cards = []
for slug in ['velora-set', 'lilac-brown-set', 'trust-black-set', 'lilac-set', 'lilac-brown-clock-set', 'leyenda-brown-oval-set']:
    product = products[slug]
    photo = next(image for image in product['images'] if image['storage_name'] == product['primary'])
    shutil.copyfile(Path(plan['source']) / photo['path'], OUT / 'photos' / (slug+'.jpg'))
    left, top, right, bottom = bounds[Path(product['primary']).stem]
    scale = min(2.5, .88/max(right-left, bottom-top))
    x, y = (.5-(left+right)/2)*scale*100, (.5-(top+bottom)/2)*scale*100
    cards.append(f'''<article><div class="photo"><img src="photos/{slug}.jpg" alt="{html.escape(product['name_ar'])}" style="transform:translate({x}%,{y}%) scale({scale})"></div>
    <h2>{html.escape(product['name_ar'])}</h2><div class="details"><span>{product['piece_count']} قطعة</span><span>السعر عند الطلب</span></div><div class="dots"><i></i><i></i></div><div class="button">اكتشف الطقم ←</div></article>''')
page = '''<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>تصورات خلفية Kent — معاينة فقط</title>
<style>
*{box-sizing:border-box}body{margin:0;font-family:Tahoma,Arial,sans-serif;color:#eee6da;min-height:100vh;background-attachment:fixed}
body[data-theme="1"]{background:radial-gradient(ellipse at 50% 15%,#30251e,transparent 65%),linear-gradient(145deg,#171614,#211b17 55%,#131311);background-attachment:fixed}
body[data-theme="2"]{background:radial-gradient(ellipse at 45% 0%,#fffaf2,transparent 65%),linear-gradient(135deg,#e9dfd1,#f7f2e9 50%,#e5d9c9);background-attachment:fixed}
body[data-theme="3"]{background:repeating-linear-gradient(92deg,transparent 0 9px,#c4a47807 10px,transparent 12px 26px),radial-gradient(ellipse at 50% 0%,#383027,transparent 70%),linear-gradient(130deg,#211d19,#2b241e,#1b1916);background-attachment:fixed}
header{background:#171512f5;border-bottom:1px solid #74644c;padding:18px 24px;position:sticky;top:0;z-index:2;text-align:center;box-shadow:0 5px 20px #0003}
header p{font-size:13px;color:#c7b9a5;margin:10px 0 0}.choices{display:flex;justify-content:center;gap:10px;flex-wrap:wrap}button{font:inherit;font-size:14px;cursor:pointer;padding:10px 18px;border:1px solid #74644c;background:transparent;color:#eee6da;border-radius:24px}button[aria-pressed="true"]{background:#e1c395;color:#211b15;border-color:#e1c395}
main{max-width:1320px;margin:0 auto;padding:48px 30px 70px}.intro{text-align:center;margin:0 0 32px}.intro b{font-family:Georgia,serif;font-size:34px;letter-spacing:4px}.intro p{opacity:.8;font-size:14px}body[data-theme="2"] .intro{color:#403426}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px}article{min-width:0;background:#261f1a;border:1px solid #5b5146;border-radius:12px;padding:14px 14px 18px;box-shadow:0 8px 25px #0002}.photo{aspect-ratio:1;background:#e5d8ca;border-radius:7px;overflow:hidden;position:relative}.photo img{position:absolute;width:100%;height:100%;object-fit:contain;mix-blend-mode:multiply;transform-origin:center}h2{font-size:18px;line-height:1.6;margin:20px 3px 10px;min-height:58px}.details{display:flex;justify-content:space-between;color:#c1b7a8;font-size:15px}.dots{display:flex;gap:8px;margin:18px 3px}.dots i{width:17px;height:17px;border-radius:50%;background:#824731;border:1px solid #b8aa9180}.dots i+i{background:#171717}.button{border:1px solid #b8aa91;border-radius:6px;padding:12px;text-align:center;font-size:14px}
@media(max-width:800px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}main{padding:30px 16px}.grid{gap:14px}h2{font-size:15px}}@media(max-width:480px){.grid{grid-template-columns:1fr}header{position:static}.choices button{font-size:12px;padding:9px}.intro b{font-size:28px}}
</style><body data-theme="1"><header><div class="choices"><button data-choice="1" aria-pressed="true">١ · فحمي دافئ — المقترح الأساسي</button><button data-choice="2" aria-pressed="false">٢ · شامبين فاتح</button><button data-choice="3" aria-pressed="false">٣ · جوز داكن بملمس خفيف</button></div><p>معاينة مستقلة للخلفيات فقط — الصور الأصلية نفسها في كل اختيار — لم يتم تغيير الموقع</p></header><main><div class="intro"><b>KENT</b><p>مقارنة الخلفيات مع صور المنتجات الفعلية</p></div><div class="grid">CARDS</div></main><script>document.querySelectorAll('[data-choice]').forEach(button=>button.addEventListener('click',()=>{document.body.dataset.theme=button.dataset.choice;document.querySelectorAll('[data-choice]').forEach(item=>item.setAttribute('aria-pressed',String(item===button)))}))</script></body></html>'''
(OUT / 'preview.html').write_text(page.replace('CARDS', ''.join(cards)), encoding='utf8')
print(OUT / 'preview.html')
