import cutout0 from '../assets/product-cutouts/trust-set-studio-v1.webp'
import cutout1 from '../assets/product-cutouts/brown-walnut-set-studio-v1.webp'
import cutout2 from '../assets/product-cutouts/linora-set-20261224-final.png'
import cutout3 from '../assets/product-cutouts/kardian-dimentio-set-studio-v1.webp'
import cutout4 from '../assets/product-cutouts/leyenda-desk-pad-studio-v1.webp'
import cutout5 from '../assets/product-cutouts/leyenda-black-nameplate-studio-v1.webp'
import cutout6 from '../assets/product-cutouts/leyenda-pen-stand-studio-v1.webp'
import cutout7 from '../assets/product-cutouts/leyenda-document-tray-studio-v1.webp'
import cutout8 from '../assets/product-cutouts/leyenda-tissue-box-studio-v1.webp'
import cutout9 from '../assets/product-cutouts/leyenda-phone-stand-studio-v1.webp'
import cutout10 from '../assets/product-cutouts/linora-desk-pad-20261223.webp'
import cutout11 from '../assets/studio-reviewed-20261231/linora-nameplate.webp'
import lilacClock from '../assets/studio-reviewed-20261231/lilac-clock.webp'
import cutout12 from '../assets/product-cutouts/brown-walnut-pen-holder-studio-v1.webp'
import cutout13 from '../assets/product-cutouts/gold-crystal-watch-1-studio-v1.webp'
import cutout14 from '../assets/product-cutouts/gold-watch-cards-thick-pen-3-studio-v1.webp'
import cutout15 from '../assets/product-cutouts/gold-watch-black-base-2pens-2-studio-v1.webp'
import cutout16 from '../assets/product-cutouts/silver-watch-black-base-2pens-2-studio-v1.webp'
import type { ImagePayload } from './types'
import { accessoryCutouts } from './accessoryStudioImages'
import { accessoryImageKeys } from './accessoryImageKeys'
import { setCutouts, setImageKeys } from './setStudioImages'
import { normalizedSetImages } from './normalizedSetImages'
import { nameplateFace } from './nameplateFaces'

// Only these inspected source photographs have approved non-generative cutouts.
// New uploads or unknown images pass through unchanged; no database mutation.
const cutouts: Record<string, string> = {
  ...accessoryCutouts,
  ...setCutouts,
  'products/trust-set/reviewed-460852': cutout0,
  'products/brown-walnut-set/reviewed-271453': cutout1,
  'products/linora-set/approved-20261223-r2': cutout2,
  'products/kardian-dimentio-set/reviewed-1416829': cutout3,
  'products/leyenda-desk-pad/Kent-Leyenda-01-desk-pad': cutout4,
  'products/leyenda-black-nameplate/reviewed-166571': cutout5,
  'products/leyenda-pen-stand/Kent-Leyenda-04-pen-stand': cutout6,
  'products/leyenda-document-tray/Kent-Leyenda-03-document-tray': cutout7,
  'products/leyenda-tissue-box/Kent-Leyenda-02-tissue-box': cutout8,
  'products/leyenda-phone-stand/Kent-Leyenda-06-phone-stand': cutout9,
  'products/linora-desk-pad/approved-20261223-r2': cutout10,
  'products/linora-nameplate/Kent-Linora-02-nameplate-bg': cutout11,
  'products/brown-walnut-pen-holder/Kent-BrownWalnut-02-pen-holder-bg': cutout12,
  'crystal/covers/gold-crystal-watch-1': cutout13,
  'crystal/covers/gold-watch-cards-thick-pen-3': cutout14,
  'crystal/covers/gold-watch-black-base-2pens-2': cutout15,
  'crystal/covers/silver-watch-black-base-2pens-2': cutout16,
  // Every reviewed set uses the same visible area and ground line, not file bounds.
  ...normalizedSetImages,
  // The catalogue renamed this same walnut photograph; retain its transparent copy.
  'products/joooz-set/joooz-set': cutout1,
}

/** Exact image identity from existing catalogue metadata, for shared image views. */
export function isAccessoryStudioImage(src: string | undefined): boolean {
  if (!src) return false
  try {
    const path = new URL(src, 'https://kent.invalid').pathname
    const rendition = path.match(/\/renditions\/(products\/[^/]+\/[^/]+)\/[^/]+$/)
    const original = path.match(/\/(products\/[^/]+\/[^/]+)\.[^/.]+$/)
    const key = rendition?.[1] ?? original?.[1]
    return Boolean(key && accessoryImageKeys.has(key))
  } catch {
    return false
  }
}

/** Set identity comes from the catalogue's full-set records, never image/name guesses. */
export function isSetStudioImage(src: string | undefined): boolean {
  if (!src) return false
  try {
    const path = new URL(src, 'https://kent.invalid').pathname
    const rendition = path.match(/\/renditions\/(products\/[^/]+\/[^/]+)\/[^/]+$/)
    const original = path.match(/\/(products\/[^/]+\/[^/]+)\.[^/.]+$/)
    const key = rendition?.[1] ?? original?.[1]
    return Boolean(key && setImageKeys.has(key))
  } catch {
    return false
  }
}

export function studioImageUrl(src: string | undefined): string | undefined {
  if (!src) return src
  let path: string
  try {
    path = new URL(src, 'https://kent.invalid').pathname
  } catch {
    return src
  }
  if (/\/products\/clean-20261229\/lilac-clock-eebcaf7e5057(?:\.|\/)/.test(path)) return lilacClock
  const rendition = path.match(/\/renditions\/(products\/[^/]+\/[^/]+)\/[^/]+$/)
  const original = path.match(/\/((?:products\/[^/]+|crystal\/covers)\/[^/]+)\.[^/.]+$/)
  const key = rendition?.[1] ?? original?.[1]
  return (key && cutouts[key]) || src
}

/** Recover reviewed nameplate identity even after a card has resolved its local asset. */
export function nameplateImageSource(src: string | undefined): string | undefined {
  if (!src) return undefined
  const resolved = studioImageUrl(src)
  for (const [key, asset] of Object.entries(cutouts)) {
    if (asset !== resolved) continue
    const original = `/${key}.png`
    if (nameplateFace(original)) return original
  }
  return undefined
}

/** A presentation copy keeps metadata/original URLs and never mutates API data. */
export function studioImage(image: ImagePayload | null | undefined): ImagePayload | null {
  if (!image) return null
  const source = image.renditions.card ?? image.src
  const src = studioImageUrl(source)!
  if (src === source) return image
  return {
    ...image,
    src,
    srcset: '',
    renditions: { thumb: src, card: src, large: src, zoom: src },
  }
}
