from pathlib import Path
p=Path('frontend/src/lib/nameplate.ts');s=p.read_text('utf8');s="import { fontScale, ornamentPlacement, type NameplateOptions } from './nameplateDecoration'\n"+s
# options appended so existing callers remain compatible.
s=s.replace('  logos: File[] = [],\n)', '  logos: File[] = [],\n  options: NameplateOptions = {},\n)')
s=s.replace('  logos: HTMLImageElement[] = [],\n)', '  logos: HTMLImageElement[] = [],\n  options: NameplateOptions = {},\n)')
s=s.replace('await loadNameplateLogos(logos))','await loadNameplateLogos(logos), options)')
s=s.replace('samplePhoto, engraving, logos)','samplePhoto, engraving, logos, options)')
needle='  ctx.save()\n  ctx.translate(panel.x + panel.w / 2, panel.y + panel.h / 2)'
replacement='''  if (options.plate_color === 'gold' || options.plate_color === 'silver') {
    ctx.save()
    const surface = ctx.createLinearGradient(0, panel.y, 0, panel.y + panel.h)
    const colors = options.plate_color === 'gold' ? ['#ead88a', '#c9ad48', '#e1c76c'] : ['#e0e2e4', '#b8bdc2', '#d9dde0']
    colors.forEach((color, i) => surface.addColorStop(i / 2, color))
    ctx.fillStyle = surface
    if (face) { ctx.scale(w / 100, h / 100); ctx.fill(new Path2D(face.path)) }
    else ctx.fillRect(panel.x, panel.y, panel.w, panel.h)
    ctx.restore()
  }
  ctx.save()
  ctx.translate(panel.x + panel.w / 2, panel.y + panel.h / 2)'''
s=s.replace(needle,replacement)
needle='  const gold = ctx.createLinearGradient'
s=s.replace(needle,'''  if (options.ornament && options.ornament !== 'none') {
    const decoration = ornamentPlacement(options.ornament, panel.w, panel.h)
    ctx.save()
    ctx.translate(-panel.w / 2, -panel.h / 2)
    ctx.strokeStyle = engraving === 'silver' ? '#c0c5ce' : engraving === 'black' ? '#151515' : '#d2ad6a'
    ctx.lineWidth = Math.max(0.65, panel.w / 1000)
    ctx.beginPath()
    for (const points of decoration.paths) points.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))
    ctx.stroke()
    ctx.restore()
    const [x, y, width, height] = decoration.text
    ctx.translate(x + width / 2 - panel.w / 2, y + height / 2 - panel.h / 2)
    panel.w = width; panel.h = height
  }
  const scale = options.font_scale == null ? 1 : fontScale(options.font_scale)
'''+needle)
s=s.replace('const size = Math.min((sizeCqw / 100) * w, maxSize)','const baseSize = Math.min((sizeCqw / 100) * w, maxSize)\n    const size = Math.min(baseSize * scale, maxSize * 1.15)')
s=s.replace("design: { line1?: string; line2?: string; style?: string; engraving?: string }", "design: { line1?: string; line2?: string; style?: string; engraving?: string; plate_color?: string; font_scale?: string; ornament?: string }")
s=s.replace("colors[design.engraving ?? '']?.[lang]]", "colors[design.engraving ?? '']?.[lang],\n    design.plate_color && design.plate_color !== 'original' ? (lang === 'ar' ? `لوحة ${design.plate_color === 'gold' ? 'ذهبية' : 'فضية'}` : `${design.plate_color} plate`) : '',\n    design.font_scale ? `${Math.round(Number(design.font_scale) * 100)}%` : '',\n    design.ornament && design.ornament !== 'none' ? `${lang === 'ar' ? 'زخرفة' : 'Ornament'} ${design.ornament.replace('cad-', '')}` : '']")
p.write_text(s,encoding='utf8')
p=Path('frontend/src/components/product/NameplatePhoto.tsx');s=p.read_text('utf8');s="import type { NameplateOptions } from '@/lib/nameplateDecoration'\n"+s;s=s.replace('const NO_LOGOS: File[] = []','const NO_LOGOS: File[] = []\nconst NO_OPTIONS: NameplateOptions = {}');s=s.replace('  logos = NO_LOGOS,','  logos = NO_LOGOS,\n  options = NO_OPTIONS,');s=s.replace('  logos?: File[]','  logos?: File[]\n  options?: NameplateOptions');s=s.replace('if (productPhoto || nameplateFace(src))','if (productPhoto || nameplateFace(src) || options !== NO_OPTIONS)');s=s.replace('        logos={logos}','        logos={logos}\n        options={options}');s=s.replace('  logos,\n}:','  logos,\n  options,\n}:');s=s.replace('  logos: File[]','  logos: File[]\n  options: NameplateOptions');s=s.replace("artwork.images : [])","artwork.images : [], options)");s=s.replace('logos, artwork])','logos, artwork, options])');p.write_text(s,encoding='utf8')
p=Path('frontend/src/pages/PersonalizationPage.tsx');s=p.read_text('utf8');s="import { NAMEPLATE_ORNAMENTS, ornamentPath } from '@/lib/nameplateDecoration'\n"+s;s=s.replace("  const [showPrice,", "  const [plateColor, setPlateColor] = useState('original')\n  const [fontScale, setFontScale] = useState(1)\n  const [ornament, setOrnament] = useState('none')\n  const designOptions = { plate_color: plateColor, font_scale: fontScale, ornament }\n  const [showPrice,");s=s.replace("    surface: 'original',","    surface: 'original',\n    plate_color: plateColor,\n    font_scale: String(fontScale),\n    ornament,");s=s.replace('              files,\n','              files,\n              designOptions,\n');s=s.replace('                logos={files}','                logos={files}\n                options={designOptions}')
start=s.index('            <small className="signature-hint">',s.index("<EngravingPicker value={engraving}"));end=s.index('          <button',start)
s=s[:start]+'''          </fieldset>
          <fieldset className="signature-row">
            <legend>{tr('لون اللوحة', 'Plate color')}</legend>
            <div className="signature-choices">
              {(['original', 'gold', 'silver'] as const).map(color => (
                <button className="choice" type="button" key={color} aria-pressed={plateColor === color} onClick={() => setPlateColor(color)}>
                  {color === 'original' ? tr('لون اللوحة الأصلي', 'Original plate') : color === 'gold' ? tr('ذهبي', 'Gold') : tr('فضي', 'Silver')}
                </button>
              ))}
            </div>
          </fieldset>
          <label className="signature-row">
            <span>{tr('حجم الكتابة', 'Lettering size')} — {Math.round(fontScale * 100)}%</span>
            <input name="fontScale" type="range" min="70" max="130" step="5" value={Math.round(fontScale * 100)} onChange={e => setFontScale(Number(e.target.value) / 100)} />
            <small className="signature-hint">{tr('تكبير وتصغير الاسم والمسمى مع الحفاظ على حدود مساحة الكتابة.', 'Resize the name and title within the lettering area.')}</small>
          </label>
          <fieldset className="signature-row">
            <legend>{tr('زخارف اللوحة', 'Plate ornaments')}</legend>
            <div className="signature-ornaments">
              <button type="button" className="choice" aria-pressed={ornament === 'none'} onClick={() => setOrnament('none')}>{tr('بدون زخرفة إضافية', 'No added ornament')}</button>
              {NAMEPLATE_ORNAMENTS.map(item => (
                <button type="button" className="choice" key={item.id} aria-pressed={ornament === item.id} onClick={() => setOrnament(item.id)}>
                  <svg viewBox={`-1 -1 ${item.width + 2} ${item.height + 2}`} aria-hidden="true"><path d={ornamentPath(item)} fill="none" stroke="currentColor" strokeWidth="0.25" /></svg>
                  <span>{tr('زخرفة', 'Ornament')} {item.id.replace('cad-', '')}</span>
                </button>
              ))}
            </div>
          </fieldset>
'''+s[end:];p.write_text(s,encoding='utf8')
p=Path('frontend/src/stores/cart.ts');s=p.read_text('utf8').replace('    engraving: string','    engraving: string\n    plate_color?: string\n    font_scale?: string\n    ornament?: string');p.write_text(s,encoding='utf8')
p=Path('frontend/src/styles/personalization-preview.css');s=p.read_text('utf8')+'''\n.signature-ornaments { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; max-height: 320px; overflow-y: auto; padding: 4px; }
.signature-ornaments .choice { min-width: 0; display: flex; flex-direction: column; justify-content: center; gap: 5px; min-height: 76px; }
.signature-ornaments svg { width: 100%; height: 40px; }
.signature-row input[type='range'] { width: 100%; accent-color: var(--gold, #b59158); }
''';p.write_text(s,encoding='utf8')
