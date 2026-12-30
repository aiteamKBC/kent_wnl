"""Inventory the final product reference and prepare inspection-only contact sheets."""
from pathlib import Path
import hashlib
import json
from PIL import Image, ImageOps, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(r"G:\Downloads\New folder\All Product")
OUT = ROOT / "output/catalog-reference-20261227"
OUT.mkdir(parents=True, exist_ok=True)
rows = []
for folder in sorted(SOURCE.iterdir()):
    if not folder.is_dir():
        continue
    number = int(folder.name.split(" - ")[0])
    images = []
    for path in sorted(folder.rglob("*.jpg")):
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            size = list(image.size)
        images.append({"path": str(path.relative_to(SOURCE)), "bytes": path.stat().st_size,
                       "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "size": size})
    rows.append({"number": number, "folder": folder.name, "excluded_crystal": 28 <= number <= 37, "images": images})
(OUT / "inventory.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
def sheet(images, path, cols=4, cell=(420, 350)):
    canvas = Image.new("RGB", (cols * cell[0], ((len(images)+cols-1)//cols) * cell[1]), "#eeeeee")
    draw = ImageDraw.Draw(canvas)
    for index, (label, source) in enumerate(images):
        x,y=(index%cols)*cell[0],(index//cols)*cell[1]
        with Image.open(source) as original:
            thumb=ImageOps.contain(original.convert("RGB"),(cell[0]-8,cell[1]-35))
            canvas.paste(thumb,(x+(cell[0]-thumb.width)//2,y+30))
        draw.text((x+8,y+8),label,fill="black")
    canvas.save(path)
review=[]
for row in rows:
    if row['excluded_crystal']:
        continue
    full=[i for i in row['images'] if '01_Full_Set' in i['path']]
    chosen=(full or row['images'])[:1]
    for item in chosen:
        review.append((str(row['number']),SOURCE/item['path']))
for start in range(0,len(review),12):
    sheet(review[start:start+12],OUT/f"groups-{start//12+1}.jpg")
for row in rows:
    if row['excluded_crystal']:
        continue
    dims=[i for i in row['images'] if 'With_Dimensions' in i['path'] or 'Zoom' in i['path']]
    for start in range(0,len(dims),9):
        sheet([(Path(i['path']).stem,SOURCE/i['path']) for i in dims[start:start+9]],
              OUT/f"dimensions-{row['number']:02}-{start//9+1}.jpg",cols=3,cell=(650,570))
print(json.dumps([{'n':r['number'],'folder':r['folder'],'excluded':r['excluded_crystal'],
                  'count':len(r['images']),'categories':sorted({Path(i['path']).parts[1] for i in r['images']}),
                  'files':[Path(i['path']).name for i in r['images'] if 'Without' in i['path']]} for r in rows],ensure_ascii=False))
