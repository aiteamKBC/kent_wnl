from pathlib import Path
import pypdfium2 as pdfium
from PIL import Image,ImageDraw
out=Path('output/catalogue-price-audit');doc=pdfium.PdfDocument(str(next(Path('G:/Downloads').glob('*8 Collection Review.pdf'))))
for start in range(0,len(doc),6):
 sheet=Image.new('RGB',(1200,1800),'#999999');d=ImageDraw.Draw(sheet)
 for j in range(start,min(start+6,len(doc))):
  page=doc[j];im=page.render(scale=1.2).to_pil().convert('RGB');im.save(out/f'page-{j+1:02}.jpg',quality=90)
  im.thumbnail((590,560));x=(j-start)%2*600;y=(j-start)//2*600
  sheet.paste(im,(x,y+25));d.text((x+12,y+5),f'PAGE {j+1}',fill='black')
 sheet.save(out/f'sheet-{start+1:02}.jpg',quality=90)
 print(start+1,flush=True)
