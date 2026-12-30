"""Bundle the same OFL fonts as the client, with Arabic and Latin glyph coverage."""
import json
import re
import shutil
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.merge import Merger

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'backend/apps/orders/engraving_fonts'
styles = json.loads((OUT / 'styles.json').read_text('utf8'))
manifest = {}
for style in styles:
    record = {}
    for script in ['ar', 'en']:
        family = (style['family'] if script == 'ar' else style['latin']).split(',')[0].strip(" '\"")
        package = family.lower().replace(' ', '-')
        base = ROOT / 'frontend/node_modules/@fontsource' / package
        for line, desired in [('name', style['weight'] if script == 'ar' else style.get('latinWeight', 500)), ('title', 500)]:
            subset = 'arabic' if script == 'ar' else 'latin'
            choices = list((base / 'files').glob(f'{package}-{subset}-*-normal.woff2'))
            source = min(choices, key=lambda p: abs(int(re.search(r'-(\d+)-normal', p.name)[1])-desired))
            weight = int(re.search(r'-(\d+)-normal', source.name)[1])
            name = f'{package}-{script}-{weight}.ttf'
            target = OUT / name
            if not target.exists():
                font = TTFont(source)
                font.flavor = None
                font.save(target)
                if script == 'ar':
                    latin = base / 'files' / f'{package}-latin-{weight}-normal.woff2'
                    latin_font = TTFont(latin); latin_font.flavor = None
                    temporary = OUT / '_latin.ttf'; latin_font.save(temporary)
                    merged = Merger().merge([str(target), str(temporary)])
                    merged.save(target)
                    temporary.unlink()
                license_file = base / 'LICENSE'
                if license_file.exists(): shutil.copyfile(license_file, OUT / f'{package}-LICENSE.txt')
            record[f'{script}_{line}'] = name
    manifest[style['id']] = record
(OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf8')
print(f'Prepared {len(styles)} styles using {len(list(OUT.glob("*.ttf")))} bundled font files.')
