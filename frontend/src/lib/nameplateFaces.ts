/** Editable engraving surfaces in the reviewed catalogue photographs.
 * Coordinates are percentages of the uncropped source image. The live preview
 * and catalogue previews share these surfaces; source files are never changed.
 */
import referenceFaces from './referenceNameplateFaces.json'

export type NameplateFace = {
  path: string
  panel: [number, number, number, number]
  tone: 'silver' | 'gold' | 'black' | 'wood'
  tilt?: number
  blank?: boolean
  reference?: boolean
}

const silverArch: NameplateFace = {
  path: 'M17 34 Q50 8 83 34 L83 69 L17 69 Z',
  panel: [21, 35, 79, 62],
  tone: 'silver',
}
const smallArch: NameplateFace = {
  path: 'M27 45 Q28 45 28 42.5 Q51 34 76 43 Q76 45 77 45 L77 54.2 L26.5 53.5 L26.5 45 Z',
  panel: [30, 42, 74, 52],
  tone: 'silver',
}
export const NAMEPLATE_FACES: Record<string, NameplateFace> = {
  'trust-nameplate': { ...silverArch, path: 'M17 32 Q50 7 83 32 L83 68 L17 68 Z' },
  'trust-black-nameplate': silverArch,
  'silver-nameplate': { ...silverArch, path: 'M17 35 Q50 9 83 35 L83 68 L17 68 Z' },
  'trust-brown-nameplate': {
    path: 'M20 28 Q51 6 84 28 L81 60 L22 61 Z',
    panel: [27, 29, 78, 55],
    tone: 'gold',
  },
  'brown-walnut-nameplate': {
    path: 'M17.5 22 Q17.5 19 20 19 L80 19 Q82.5 19 82.5 24 L82.5 74 L17.5 74 Z',
    panel: [22, 27, 78, 61],
    tone: 'gold',
  },
  'linora-nameplate': {
    path: 'M18 17.5 L73.5 33.5 L73 65.5 L18 48 Z',
    panel: [22, 31, 69, 49],
    tone: 'gold',
    tilt: 10,
  },
  'green-nameplate': {
    path: 'M9 19 Q49 15 90 42 L89 52 Q48 36 10 32 Z',
    panel: [13, 25, 85, 40],
    tone: 'silver',
    tilt: 7,
  },
  'silver-v2-nameplate': {
    path: 'M9 20 Q49 16 90 42 L89 52 Q48 37 10 33 Z',
    panel: [13, 26, 85, 41],
    tone: 'silver',
    tilt: 7,
  },
  'doba-nameplate': {
    path: 'M12 31 Q50 15 90 31 L89 43 L12 43 Z',
    panel: [15, 31, 84, 41],
    tone: 'silver',
  },
  'cardian-bino-nameplate': {
    path: 'M9 35 Q49 31 90 47 L89 51.5 Q49 44 10.5 40.5 Z',
    panel: [14, 38, 85, 46],
    tone: 'gold',
    tilt: 8,
  },
  'quadrad-nameplate': {
    path: 'M11 41 Q51 35 90 41 L89 48 L12 48 Z',
    panel: [15, 40, 86, 47],
    tone: 'gold',
  },
  'lilac-nameplate': {
    ...smallArch,
    path: 'M28 42 Q50 32 77 43.5 L76.8 51 L28.5 49 Z',
    panel: [32, 41, 73, 48],
  },
  'lilac-brown-nameplate': {
    path: 'M19.5 38 Q47 27 82.5 42 L82 51.8 L19.5 47.5 Z',
    panel: [24, 38, 77, 47],
    tone: 'gold',
    tilt: 4,
  },
  'leyenda-black-nameplate': smallArch,
  'leyenda-brown-nameplate': {
    path: 'M18 42 Q19.5 42 19.5 39.5 Q49 28.5 78.5 42 Q78.5 44 80 44 L79 54.3 L18.5 51.5 Z',
    panel: [23, 40, 75, 49],
    tone: 'gold',
  },
  'velora-nameplate': {
    path: 'M11 30 L86 34 L85 57 L12 49 Z',
    panel: [17, 35, 80, 48],
    tone: 'gold',
    tilt: 5,
  },
  'refinado-nameplate': {
    path: 'M22 19 L78 24 L78 64 L21 58 Z',
    panel: [26, 30, 74, 52],
    tone: 'black',
    tilt: 2,
    blank: true,
  },
  'kardian-dimentio-nameplate': {
    path: 'M10 40 Q49 34 89 39 L88 49 L11 49 Z',
    panel: [16, 40, 83, 47],
    tone: 'black',
    blank: true,
  },
  'leyenda-letter-holder': {
    path: 'M21 35 Q47 39 76 55 L75 60 Q46 49 21 43 Z',
    panel: [26, 41, 70, 49],
    tone: 'wood',
    tilt: 16,
    blank: true,
  },
}

export function nameplateFace(src: string): NameplateFace | undefined {
  // Reviewed replacement photograph: same holder, newly cropped source canvas.
  if (/\/products\/clean-20261229\/walnut-nameplate-4f0c2c15aeb7(?:\.|\/)/.test(src)) {
    return {
      path: 'M20 20 L79 20 Q82 20 82 25 L81.5 68 L18.5 68 L18.2 25 Q18 20 20 20 Z',
      panel: [21, 25, 79, 60],
      tone: 'gold',
      reference: true,
    }
  }
  const reference = src.match(/\/products\/reference-20261227\/([a-f0-9]{32})(?:\.|\/)/)?.[1]
  if (reference) return (referenceFaces as unknown as Record<string, NameplateFace>)[reference]
  const slug = src.match(/\/products\/([^/]+)\//)?.[1]
  return slug ? NAMEPLATE_FACES[slug] : undefined
}
