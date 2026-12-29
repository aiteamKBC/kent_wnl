from PIL import Image
from pathlib import Path
im=Image.open('output/home-studio-review/round2/final-390-dark.png');im.crop((0,650,390,1500)).save('output/home-studio-review/round2/mobile-sets-crop.png')
