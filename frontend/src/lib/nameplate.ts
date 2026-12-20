import { assetUrl } from '@/lib/assets'
/**
 * Nameplate preview geometry and the PNG snapshot (spec §9.5). The photo
 * (brand/reference-mockups/9.png, engraving painted out by scripts/crop_reference_images.py)
 * has an empty leather panel; the text is engraved over it.
 */
// Engraving typefaces only (the customer's choice); the site's own fonts load in index.css.
import '@fontsource/amiri/400.css'
import '@fontsource/amiri/700.css'
import '@fontsource/amiri/400-italic.css'
import '@fontsource/cormorant-garamond/500.css'
import '@fontsource/cormorant-garamond/500-italic.css'
import '@fontsource/noto-naskh-arabic/700.css'
import '@fontsource/noto-naskh-arabic/400.css'
import '@fontsource/aref-ruqaa/700.css'
import '@fontsource/aref-ruqaa/400.css'
import '@fontsource/noto-nastaliq-urdu/700.css'
import '@fontsource/noto-nastaliq-urdu/400.css'
import '@fontsource/noto-kufi-arabic/600.css'
import '@fontsource/noto-kufi-arabic/400.css'
import '@fontsource/cairo/600.css'
import '@fontsource/cairo/400.css'
import '@fontsource/libre-baskerville/400.css'
import '@fontsource/libre-baskerville/700.css'
import '@fontsource/lora/500.css'
import '@fontsource/lora/400.css'
import '@fontsource/tajawal/400.css'
import '@fontsource/tajawal/700.css'
import '@fontsource/changa/400.css'
import '@fontsource/changa/600.css'
import '@fontsource/reem-kufi/400.css'
import '@fontsource/reem-kufi/600.css'
import '@fontsource/ibm-plex-sans-arabic/400.css'
import '@fontsource/ibm-plex-sans-arabic/600.css'
import '@fontsource/noto-sans-arabic/400.css'
import '@fontsource/noto-sans-arabic/600.css'
import '@fontsource/cormorant-garamond/400.css'
import '@fontsource/playfair-display/400.css'
import '@fontsource/playfair-display/500.css'
import '@fontsource/cinzel/400.css'
import '@fontsource/cinzel/500.css'
import '@fontsource/montserrat/400.css'
import '@fontsource/montserrat/500.css'
import '@fontsource/raleway/400.css'
import '@fontsource/raleway/500.css'
import '@fontsource/great-vibes/400.css'
import '@fontsource/dancing-script/400.css'
import '@fontsource/dancing-script/500.css'

export const NAMEPLATE_PHOTO = {
  src: assetUrl('/images/ref/nameplate-photo.webp'),
  width: 796,
  height: 587,
}

// The leather panel in the photo, as fractions of the image (left, top, right, bottom).
export const PANEL = { left: 0.262, top: 0.385, right: 0.738, bottom: 0.565 }
export const TILT_DEG = -0.8

/**
 * Engraving lettering (all self-hosted, SIL OFL): the Arabic scripts, then the Latin
 * typefaces for a name written in English. `font` is the typeface's own name, shown in the
 * picker. `scale` evens out each script's visual size so every name fits the plate the same
 * way (`titleScale` for the smaller title line), `leading` leaves room for tall strokes,
 * `family` sets Arabic text and `latin` sets Latin text. `hidden` keeps an older choice
 * readable on past requests without offering it in the picker.
 */
export const ENGRAVING_FONTS = [
  {
    id: 'naskh',
    group: 'ar',
    ar: 'نسخ كلاسيكي',
    en: 'Classic Naskh',
    font: 'Noto Naskh Arabic',
    family: "'Noto Naskh Arabic', serif",
    latin: "'Cormorant Garamond', serif",
    weight: 700,
    scale: 0.9,
  },
  {
    id: 'classic',
    group: 'ar',
    ar: 'أميري',
    en: 'Amiri',
    font: 'Amiri',
    family: "'Amiri', serif",
    latin: "'Cormorant Garamond', serif",
    weight: 700,
    scale: 1,
  },
  {
    id: 'ruqaa',
    group: 'ar',
    ar: 'رقعة',
    en: 'Ruqaa',
    font: 'Aref Ruqaa',
    family: "'Aref Ruqaa', serif",
    latin: "'Cormorant Garamond', serif",
    weight: 700,
    scale: 1,
  },
  {
    id: 'kufi',
    group: 'ar',
    ar: 'كوفي',
    en: 'Kufi',
    font: 'Noto Kufi Arabic',
    family: "'Noto Kufi Arabic', sans-serif",
    latin: "'Inter', sans-serif",
    weight: 600,
    scale: 0.8,
    leading: 1.6,
  },
  {
    id: 'modern',
    group: 'ar',
    ar: 'عصري',
    en: 'Modern',
    font: 'Cairo',
    family: "'Cairo', sans-serif",
    latin: "'Inter', sans-serif",
    weight: 600,
    scale: 0.92,
  },
  {
    id: 'nastaliq',
    group: 'ar',
    hidden: true,
    ar: 'فارسي',
    en: 'Farsi (Nastaliq)',
    font: 'Noto Nastaliq Urdu',
    family: "'Noto Nastaliq Urdu', serif",
    latin: "'Cormorant Garamond', serif",
    weight: 700,
    scale: 0.72,
    titleScale: 0.95,
    leading: 2.1,
  },
  {
    id: 'tajawal',
    group: 'ar',
    ar: 'تجوال',
    en: 'Tajawal',
    font: 'Tajawal',
    family: "'Tajawal', sans-serif",
    latin: "'Inter', sans-serif",
    weight: 700,
    scale: 0.95,
  },
  {
    id: 'changa',
    group: 'ar',
    ar: 'شانجا',
    en: 'Changa',
    font: 'Changa',
    family: "'Changa', sans-serif",
    latin: "'Inter', sans-serif",
    weight: 600,
    scale: 0.85,
  },
  {
    id: 'reem-kufi',
    group: 'ar',
    ar: 'ريم كوفي',
    en: 'Reem Kufi',
    font: 'Reem Kufi',
    family: "'Reem Kufi', sans-serif",
    latin: "'Inter', sans-serif",
    weight: 600,
    scale: 0.9,
  },
  {
    id: 'ibm-arabic',
    group: 'ar',
    ar: 'آي بي إم عربي',
    en: 'IBM Plex Sans Arabic',
    font: 'IBM Plex Sans Arabic',
    family: "'IBM Plex Sans Arabic', sans-serif",
    latin: "'Inter', sans-serif",
    weight: 600,
    scale: 0.92,
  },
  {
    id: 'noto-sans-arabic',
    group: 'ar',
    ar: 'نوتو عربي',
    en: 'Noto Sans Arabic',
    font: 'Noto Sans Arabic',
    family: "'Noto Sans Arabic', sans-serif",
    latin: "'Inter', sans-serif",
    weight: 600,
    scale: 0.9,
  },
  {
    id: 'lora',
    group: 'en',
    ar: 'Lora',
    en: 'Lora',
    font: 'Lora',
    family: "'Noto Naskh Arabic', serif",
    latin: "'Lora', serif",
    weight: 700,
    scale: 0.9,
  },
  {
    id: 'baskerville',
    group: 'en',
    ar: 'Libre Baskerville',
    en: 'Libre Baskerville',
    font: 'Libre Baskerville',
    latinWeight: 400,
    family: "'Noto Naskh Arabic', serif",
    latin: "'Libre Baskerville', serif",
    weight: 700,
    scale: 0.9,
  },
  {
    id: 'inter',
    group: 'en',
    ar: 'Inter',
    en: 'Inter',
    font: 'Inter',
    family: "'Cairo', sans-serif",
    latin: "'Inter', sans-serif",
    weight: 600,
    scale: 0.92,
  },
  {
    id: 'cormorant',
    group: 'en',
    ar: 'Cormorant Garamond',
    en: 'Cormorant Garamond',
    font: 'Cormorant Garamond',
    family: "'Noto Naskh Arabic', serif",
    latin: "'Cormorant Garamond', serif",
    weight: 700,
    latinWeight: 500,
    scale: 0.9,
  },
  {
    id: 'playfair',
    group: 'en',
    ar: 'Playfair Display',
    en: 'Playfair Display',
    font: 'Playfair Display',
    family: "'Noto Naskh Arabic', serif",
    latin: "'Playfair Display', serif",
    weight: 700,
    latinWeight: 500,
    scale: 0.9,
  },
  {
    id: 'cinzel',
    group: 'en',
    ar: 'Cinzel',
    en: 'Cinzel',
    font: 'Cinzel',
    family: "'Noto Naskh Arabic', serif",
    latin: "'Cinzel', serif",
    weight: 700,
    latinWeight: 500,
    scale: 0.9,
  },
  {
    id: 'montserrat',
    group: 'en',
    ar: 'Montserrat',
    en: 'Montserrat',
    font: 'Montserrat',
    family: "'Noto Naskh Arabic', serif",
    latin: "'Montserrat', sans-serif",
    weight: 700,
    latinWeight: 500,
    scale: 0.9,
  },
  {
    id: 'raleway',
    group: 'en',
    ar: 'Raleway',
    en: 'Raleway',
    font: 'Raleway',
    family: "'Noto Naskh Arabic', serif",
    latin: "'Raleway', sans-serif",
    weight: 700,
    latinWeight: 500,
    scale: 0.9,
  },
  {
    id: 'great-vibes',
    group: 'en',
    ar: 'Great Vibes',
    en: 'Great Vibes',
    font: 'Great Vibes',
    family: "'Noto Naskh Arabic', serif",
    latin: "'Great Vibes', cursive",
    weight: 700,
    latinWeight: 400,
    scale: 0.9,
  },
  {
    id: 'dancing-script',
    group: 'en',
    ar: 'Dancing Script',
    en: 'Dancing Script',
    font: 'Dancing Script',
    family: "'Noto Naskh Arabic', serif",
    latin: "'Dancing Script', cursive",
    weight: 700,
    latinWeight: 500,
    scale: 0.9,
  },
] as const

export type EngravingStyle = (typeof ENGRAVING_FONTS)[number]['id']

export type EngravingFont = (typeof ENGRAVING_FONTS)[number] & {
  latinWeight?: number
  titleScale?: number
  leading?: number
  hidden?: boolean
}

/** The lettering a new nameplate starts with. */
export const DEFAULT_ENGRAVING: EngravingStyle = 'naskh'

export const engravingFont = (style: string): EngravingFont =>
  ENGRAVING_FONTS.find((f) => f.id === style) ?? ENGRAVING_FONTS[0]

export const isArabic = (text: string) => /[؀-ۿ]/.test(text)

/** Family, weight and size factor for a line; a title line is set one weight lighter. */
export function fontFor(style: EngravingStyle, text: string, weight?: number) {
  const font = engravingFont(style)
  const arabic = isArabic(text)
  const title = weight !== undefined
  return {
    family: arabic ? font.family : font.latin,
    weight: weight ?? (arabic ? font.weight : (font.latinWeight ?? 500)),
    scale: arabic ? ((title ? font.titleScale : undefined) ?? font.scale) : 1,
    leading: arabic ? (font.leading ?? 1.35) : 1.35,
  }
}

/** Shrink long lines so they always fit the panel (auto-fit, spec §9.5). */
export function fitSize(text: string, base: number, maxChars: number) {
  const n = Math.max(1, [...text].length)
  return n <= maxChars ? base : (base * maxChars) / n
}

/**
 * The preview as a PNG file, attached to the personalization request (spec §9.5).
 * Drawn on a canvas from the same photo and text, so it matches what the visitor saw.
 */
export async function nameplateSnapshot(
  name: string,
  title: string,
  style: EngravingStyle,
  productPhoto?: string,
  samplePhoto = NAMEPLATE_PHOTO.src,
): Promise<File | null> {
  try {
    await document.fonts.ready
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.src = productPhoto ?? samplePhoto
    await img.decode()
    const scale = 2
    const w = NAMEPLATE_PHOTO.width * scale
    const h = NAMEPLATE_PHOTO.height * scale
    const canvas = document.createElement('canvas')
    canvas.width = w
    canvas.height = h
    const ctx = canvas.getContext('2d')
    if (!ctx) return null
    if (productPhoto) {
      ctx.fillStyle = '#E5D6C8'
      ctx.fillRect(0, 0, w, h * 0.78)
      const fit = Math.min(w / img.naturalWidth, (h * 0.78) / img.naturalHeight)
      const iw = img.naturalWidth * fit,
        ih = img.naturalHeight * fit
      ctx.globalCompositeOperation = 'multiply'
      ctx.drawImage(img, (w - iw) / 2, (h * 0.78 - ih) / 2, iw, ih)
      ctx.globalCompositeOperation = 'source-over'
      ctx.fillStyle = '#291e16'
      ctx.fillRect(0, h * 0.78, w, h * 0.22)
    } else ctx.drawImage(img, 0, 0, w, h)
    const panel = productPhoto
      ? { x: 0, y: h * 0.78, w, h: h * 0.22 }
      : {
          x: PANEL.left * w,
          y: PANEL.top * h,
          w: (PANEL.right - PANEL.left) * w,
          h: (PANEL.bottom - PANEL.top) * h,
        }
    ctx.save()
    ctx.translate(panel.x + panel.w / 2, panel.y + panel.h / 2)
    ctx.rotate(productPhoto ? 0 : (TILT_DEG * Math.PI) / 180)
    const gold = ctx.createLinearGradient(0, -panel.h / 2, 0, panel.h / 2)
    gold.addColorStop(0, '#f0d9a6')
    gold.addColorStop(0.5, '#d2ad6a')
    gold.addColorStop(1, '#a67f3e')
    const draw = (text: string, sizeCqw: number, y: number, weight: number, family: string) => {
      ctx.font = `${weight} ${(sizeCqw / 100) * w}px ${family}`
      ctx.direction = isArabic(text) ? 'rtl' : 'ltr'
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillStyle = 'rgba(0,0,0,.55)'
      ctx.fillText(text, 0, y + scale)
      ctx.fillStyle = gold
      ctx.fillText(text, 0, y)
    }
    const nameFont = fontFor(style, name)
    const titleFont = fontFor(style, title, 400)
    // Make sure the chosen script is downloaded before drawing with it.
    await Promise.all([
      document.fonts.load(`${nameFont.weight} 40px ${nameFont.family}`, name),
      title ? document.fonts.load(`${titleFont.weight} 40px ${titleFont.family}`, title) : null,
    ])
    const offset = title ? panel.h * 0.16 : 0
    draw(name, fitSize(name, 5.4, 14) * nameFont.scale, -offset, nameFont.weight, nameFont.family)
    if (title)
      draw(
        title,
        fitSize(title, 2.9, 24) * titleFont.scale,
        panel.h * 0.27,
        titleFont.weight,
        titleFont.family,
      )
    ctx.restore()
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/png'))
    return blob ? new File([blob], 'nameplate-preview.png', { type: 'image/png' }) : null
  } catch {
    return null
  }
}

/** A cart line's design in one short line: name · title · lettering (page language). */
export function designSummary(
  design: { line1?: string; line2?: string; style?: string },
  lang: 'ar' | 'en',
): string {
  const lettering = design.style ? engravingFont(design.style)[lang] : ''
  return [design.line1, design.line2, lettering].filter(Boolean).join(' · ')
}
