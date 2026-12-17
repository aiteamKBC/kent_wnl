// Reviewed cover identities only. These presentation assets are exclusive to crystal cards.
import asset0 from '../assets/crystal-card-scenes/gold-crystal-watch-noir-v1.png'
import asset1 from '../assets/crystal-card-scenes/gold-watch-cards-thick-pen-noir-v1.png'
import asset2 from '../assets/crystal-card-scenes/gold-watch-black-base-2pens-noir-v1.png'
import asset3 from '../assets/crystal-card-scenes/silver-watch-black-base-2pens-noir-v1.png'
import asset4 from '../assets/crystal-card-scenes/gold-watch-cards-thin-pen-noir-v1.png'
import asset5 from '../assets/crystal-card-scenes/gold-watch-cards-pen-noir-v1.png'
import asset6 from '../assets/crystal-card-scenes/gold-watch-black-pen-noir-v1.png'
import asset7 from '../assets/crystal-card-scenes/gold-crystal-watch-black-base-pens-noir-v1.png'
import asset8 from '../assets/crystal-card-scenes/silver-watch-black-base-2black-pens-noir-v1.png'
import asset9 from '../assets/crystal-card-scenes/silver-watch-cards-thin-noir-v1.png'
import asset10 from '../assets/crystal-card-scenes/silver-watch-cards-thick-pen-noir-v1.png'
import asset11 from '../assets/crystal-card-scenes/silver-watch-black-pen-card-noir-v1.png'

export type CrystalCardAsset = { src: string; shadow?: string; composite?: boolean }
const covers: Record<string, CrystalCardAsset> = {
  'crystal/covers/gold-crystal-watch-1': { src: asset0, composite: true },
  'crystal/covers/gold-watch-cards-thick-pen-3': { src: asset1, composite: true },
  'crystal/covers/gold-watch-black-base-2pens-2': { src: asset2, composite: true },
  'crystal/covers/silver-watch-black-base-2pens-2': { src: asset3, composite: true },
  'crystal/covers/gold-watch-cards-thin-pen-3': { src: asset4, composite: true },
  'crystal/covers/gold-watch-cards-pen-1': { src: asset5, composite: true },
  'crystal/covers/gold-watch-black-pen-2': { src: asset6, composite: true },
  'crystal/covers/gold-crystal-watch-black-base-pens-1': { src: asset7, composite: true },
  'crystal/covers/silver-watch-black-base-2black-pens-3': { src: asset8, composite: true },
  'crystal/covers/silver-watch-cards-thin-4': { src: asset9, composite: true },
  'crystal/covers/silver-watch-cards-thick-pen-2': { src: asset10, composite: true },
  'crystal/covers/silver-watch-black-pen-card-3': { src: asset11, composite: true },
}

/** Preserve unreviewed uploads and all non-crystal sources without guessing by product name. */
export function crystalCardAsset(source: string): CrystalCardAsset | undefined {
  try {
    const path = new URL(source, 'https://kent.invalid').pathname
    const key = path.match(/\/(crystal\/covers\/[^/]+)\.[^/.]+$/)?.[1]
    return key ? covers[key] : undefined
  } catch {
    return undefined
  }
}
