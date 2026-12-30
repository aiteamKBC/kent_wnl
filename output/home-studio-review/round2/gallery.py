from pathlib import Path
p=Path('output/home-studio-review/gallery.py');s=p.read_text('utf-8-sig').replace("Path('output/home-studio-review')","Path('output/home-studio-review/round2')").replace('مراجعة الخلفيات — PARTIAL','الأطقم والقطع — الخلفيات والتمركز').replace('صور الأطقم الثلاثة ما زالت تحتاج تفريغًا يدويًا.','تم تفريغ صور الأطقم والقطع التسع، وضبط التمركز وأحجام الكروت.');exec(compile(s,str(p),'exec'))
p=Path('output/home-studio-review/REPORT.md');s=p.read_text('utf-8-sig');s='> Superseded by [round 2 report](round2/REPORT.md): all three set backgrounds are now removed, and card/subject sizing is updated. The text below records the first delivery.\n\n'+s;p.write_text(s,encoding='utf8')

