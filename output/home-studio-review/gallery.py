from pathlib import Path
import json,html
out=Path('output/home-studio-review')
items=[(f'final-{w}-{t}.png',f'{w}px — {t}') for w in [1440,390] for t in ['light','dark']]+[(f'final-{k}-{t}.png',f'{k} — {t}') for k in ['sets','categories','pieces','crystal'] for t in ['light','dark']]
body=''.join(f'<article><h2>{html.escape(label)}</h2><a href="{name}"><img loading="lazy" src="{name}" alt="{html.escape(label)}"></a></article>' for name,label in items)
(out/'screenshots.html').write_text('<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><title>KENT — مراجعة الخلفيات</title><style>body{font:16px system-ui;background:#f7f2eb;color:#30251e;margin:32px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:24px}article{background:#fff9;border:1px solid #c8bba6;padding:16px;border-radius:12px}h2{font-size:18px}img{width:100%;max-height:600px;object-fit:contain;object-position:top}a{color:inherit}</style><h1>مراجعة الخلفيات — PARTIAL</h1><p>لقطات فعلية من الموقع المحلي. تم تقديم الصور الخارجية المتعذرة من نسخها الأصلية المحلية داخل جلسة الاختبار فقط. صور الأطقم الثلاثة ما زالت تحتاج تفريغًا يدويًا.</p><main>'+body+'</main></html>',encoding='utf8')
