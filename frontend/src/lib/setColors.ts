import { useProducts } from './queries'
import { SETS_TYPE } from './sets'
import type { Finish, ProductTile } from './types'

/**
 * Sets that are one design made in several colours, by collection slug, in the order the
 * colours are shown. Compatibility fallback for responses cached before colour families
 * were stored in the database. New responses use collection.color_family.
 */
export const COLOR_FAMILIES: Record<string, string[]> = {
  trust: ['trust', 'silver', 'trust-black', 'trust-brown'],
}

/** The family key of a collection: its group's key, or the collection itself. */
export function colorFamilyOf(collectionSlug: string): string {
  for (const [key, members] of Object.entries(COLOR_FAMILIES))
    if (members.includes(collectionSlug)) return key
  return collectionSlug
}

/** One available colour of a set: the set it belongs to, its finish, and whether it is this set. */
export type SetColor = { slug: string; finish: Finish; current: boolean }

/** Every active set, in catalogue order (the same query as the catalogue, so it is shared). */
export function useAllSets() {
  return useProducts({ type: SETS_TYPE, sort: 'position', pageSize: 48 })
}

/**
 * The colours a set is available in: its own finishes, then the other colours of its family,
 * each pointing to that colour's set. Until the list of sets loads, just its own finishes.
 */
export function setColors(product: ProductTile, sets: ProductTile[]): SetColor[] {
  const own: SetColor[] = product.finishes.map((finish) => ({
    slug: product.slug,
    finish,
    current: true,
  }))
  const family = product.collection.color_family
  const members = family
    ? [...new Set([product.collection.slug, ...sets
        .filter((s) => s.collection.color_family === family)
        .map((s) => s.collection.slug)])]
    : COLOR_FAMILIES[colorFamilyOf(product.collection.slug)]
  if (!members) return own
  const colors: SetColor[] = []
  for (const collection of members) {
    if (collection === product.collection.slug) {
      colors.push(...own)
      continue
    }
    const sibling = sets.find((s) => s.collection.slug === collection)
    const finish = sibling?.finishes[0]
    if (sibling && finish) colors.push({ slug: sibling.slug, finish, current: false })
  }
  return colors
}

/** setColors for one set, loading the list of sets when a card needs it. */
export function useSetColors(product: ProductTile): SetColor[] {
  const { data } = useAllSets()
  return setColors(product, data?.results ?? [])
}
