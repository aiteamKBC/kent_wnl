import json
from pathlib import Path
from PIL import Image
assets=json.loads(Path('output/catalog-reference-20261227/assets.json').read_text())
key='products/reference-20261227/4834ae7ac36238db589954530c056ccd.jpg'
p=Path(assets[key]['path']);im=Image.open(p);print(im.size)
im.resize((1000,1000)).save('output/promo-olive-review/source.png')
