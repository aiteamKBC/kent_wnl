import { normalizedCategoryImages } from './normalizedCategoryImages'
import { studioImageUrl } from './studioImages'

/** Category-only framing; other appearances of these products stay unchanged. */
export function categoryImageUrl(source: string | undefined): string | undefined {
  if (!source) return source
  try {
    const path = new URL(source, 'https://kent.invalid').pathname
    const rendition = path.match(/\/renditions\/(products\/[^/]+\/[^/]+)\/[^/]+$/)
    const original = path.match(/\/(products\/[^/]+\/[^/]+)\.[^/.]+$/)
    const key = rendition?.[1] ?? original?.[1]
    return (key && normalizedCategoryImages[key]) || studioImageUrl(source)
  } catch {
    return source
  }
}
