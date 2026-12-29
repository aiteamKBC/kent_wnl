from pathlib import Path
import html
out=Path('output/site-studio-review')
files=sorted(out.glob('after-*.png'))
items=''.join(f'<article><h2>{html.escape(f.stem)}</h2><a href="{f.name}"><img loading="lazy" src="{f.name}" alt="{html.escape(f.stem)}"></a></article>' for f in files)
(out/'screenshots.html').write_text('<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><title>KENT — خلفيات المنتجات</title><style>body{font:16px system-ui;margin:32px;background:#f7f2eb;color:#30251e}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:20px}article{padding:16px;background:#fff8;border:1px solid #c7b8a2;border-radius:10px}h2{font-size:15px}img{width:100%;max-height:650px;object-fit:contain;object-position:top}</style><h1>خلفيات صور المنتجات عبر الصفحات</h1><p>لقطات فعلية من المتصفح المحلي. الصور غير المفرّغة ما زالت تحتفظ بخلفيتها الأصلية المدمجة في الملف. صور السلة والدفع تستخدم بيانات اختبار داخل المتصفح فقط؛ لم يتم إرسال طلب.</p><main>'+items+'</main></html>',encoding='utf8')
