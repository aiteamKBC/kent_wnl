import json
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
assets=json.loads(Path('output/catalog-reference-20261227/assets.json').read_text('utf8'))
keys=['8b28eaa','640aee','3072dd','5d874','0d7ba3','c61678','3d110','da786','b8afd']
canvas=Image.new('RGB',(900,900),'#ded2c0'); d=ImageDraw.Draw(canvas)
for i,key in enumerate(keys):
 matches=[(k,v) for k,v in assets.items() if key in k]
 if not matches: continue
 k,v=matches[0]; im=Image.open(v['path']); im.thumbnail((290,260)); canvas.paste(im,(i%3*300,i//3*300)); d.text((i%3*300,i//3*300+265),key,fill='black'); print(k,v['path'],Image.open(v['path']).size)
canvas.save('output/home-studio-review/sources.jpg')
