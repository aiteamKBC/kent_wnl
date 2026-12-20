import { crystalCardAsset } from './crystalCardAssets'

/** Use the reviewed studio scene consistently; retain galleries for unreviewed products. */
export function crystalPresentationImages(cover: string, images: string[]): string[] {
  if (crystalCardAsset(cover)) return [cover]
  return [...new Set([cover, ...images].filter(Boolean))]
}
