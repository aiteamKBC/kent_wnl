from pathlib import Path
p=Path('output/site-studio-review/verify.py');s=p.read_text('utf8').replace("height:e.offsetHeight", "height:e.offsetHeight,cutouts:[...e.querySelectorAll('img[data-studio-cutout]')].map(i=>({transform:getComputedStyle(i).transform,blend:getComputedStyle(i).mixBlendMode,fit:getComputedStyle(i).objectFit}))")
s=s.replace("cases=[('sets'", "cases=[('office','/ar/office-setup','[data-product-studio]'),('sets'")
p.write_text(s,encoding='utf8')
