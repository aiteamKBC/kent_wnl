import json
from pathlib import Path
from PIL import Image,ImageDraw
assets=json.loads(Path('output/catalog-reference-20261227/assets.json').read_text())
out=Path('output/home-studio-review/round2');out.mkdir(exist_ok=True)
for key in ['8b28eaa0fdb65686fd918aebd88522e6','640aee4bdb40f0e59a52f6d4ceb2f7b1','3072dd51fb6c86f088e223ec7738f8a1']:
 im=Image.open(assets[f'products/reference-20261227/{key}.jpg']['path']);im.resize((1000,1000)).save(out/f'{key}.png')
