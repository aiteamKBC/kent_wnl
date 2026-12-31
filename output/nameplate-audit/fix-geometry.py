import json
from pathlib import Path
p=Path('frontend/src/lib/referenceNameplateFaces.json')
data=json.loads(p.read_text())
fix={
'lilac-brown-nameplate':('M20 17 C20 4 52 -5 78 23 Q82 27 82 32 L81 55 L21 43 Z',[27,22,75,43],5),
'lilac-nameplate':('M16 26 C18 15 48 3 80 28 Q83 30 83 33 L82 54 L17 48 Z',[23,24,76,46],2),
'green-nameplate':('M6.5 25 Q50 6 94 30 L93 46 L7 42 Z',[13,25,86,40],1),
'silver-v2-nameplate':('M6.5 23 Q50 4 94 30 L93 47 L7 41 Z',[13,23,86,40],2),
'doba-nameplate':('M14 36 Q47 39 82 57 L81 63 L15 42 Z',[22,44,75,51],17),
'leyenda-brown-oval-nameplate':('M16 26 Q49 3 80 31 Q82 32 81 37 Q82 40 84 39 L82.5 65 L16 57 L14.5 32 Q17 34 16 26 Z',[23,30,75,55],4),
'leyenda-brown-nameplate':('M17 25 C30 15 59 15 78 30 Q82 32 81 36 L80 62 L17 51 Z',[24,29,74,50],6),
'leyenda-oval-nameplate':('M17.5 29 Q48 25 79.5 43 L78.5 57.5 L19.5 41 Z',[24,34,73,49],15),
'leyenda-black-nameplate':('M16 32 Q47 25 80 42 L79 57 L18 45 Z',[23,36,74,49],11),
'refinado-nameplate':('M23 40 Q23 37 26 37 L74 39 Q78 39 78 43 L77 57 L22 54 Z',[27,42,73,53],2),
}
for v in data.values():
 if v['slug'] in fix:
  v['path'],v['panel'],v['tilt']=fix[v['slug']]
p.write_text(json.dumps(data,indent=2)+'\n')
