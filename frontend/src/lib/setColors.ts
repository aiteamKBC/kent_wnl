import { useProducts } from './queries'
import { SETS_TYPE } from './sets'
import { configurationColors } from './setConfigurations'
import type { Finish, ProductTile, SetComponent } from './types'

/** Never promote the selected colour to the front of a swatch row. */
export function stableColorOrder<T extends { finish: Finish }>(colors: T[]): T[] {
  const order = ['forest-green', 'silver', 'onyx-black', 'trust-brown']
  const rank = (slug: string) => { const index = order.indexOf(slug); return index < 0 ? order.length : index }
  return [...colors].sort((a, b) => rank(a.finish.slug) - rank(b.finish.slug) || a.finish.slug.localeCompare(b.finish.slug))
}

/** The main swatches always belong to the item currently in the large viewer. */
export function viewerColors(colors: SetColor[], piece?: SetComponent): SetColor[] {
  if (!piece) return stableColorOrder(colors)
  const variants = piece.color_variants?.length
    ? piece.color_variants
    : (piece.finishes ?? []).map((finish) => ({ slug: piece.slug, finish }))
  return stableColorOrder(variants.map((variant) => ({
    ...variant,
    current: variant.slug === piece.slug && variant.finish.slug === piece.finish?.slug,
  })))
}

/**
 * Sets that are one design made in several colours, by collection slug, in the order the
 * colours are shown. Compatibility fallback for responses cached before colour families
 * were stored in the database. New responses use collection.color_family.
 */
export const COLOR_FAMILIES: Record<string, string[]> = {
  trust: ['trust', 'silver', 'trust-black', 'trust-brown'],
  doba: ['doba', 'green'],
}

/** The family key of a collection: its group's key, or the collection itself. */
export function colorFamilyOf(collectionSlug: string): string {
  for (const [key, members] of Object.entries(COLOR_FAMILIES))
    if (members.includes(collectionSlug)) return key
  return collectionSlug
}

/** One catalogue card per design, including all of its priced configurations. */
export function setListingFamily(product: ProductTile): string {
  const slug = product.collection.slug
  if (['leyenda', 'leyenda-black', 'leyenda-brown', 'leyenda-brown-base', 'leyenda-brown-oval', 'leyenda-brown-nameplate', 'leyenda-brown-crystal', 'leyenda-black-crystal'].includes(slug)) return 'leyenda'
  if (['lilac', 'lilac-brown', 'lilac-clock', 'lilac-brown-clock'].includes(slug)) return 'lilac'
  if (['doba', 'green', 'silver-v2', 'cardian-bino', 'quadrad'].includes(slug)) return 'cardian'
  return product.collection.color_family || colorFamilyOf(slug)
}

export function uniqueSetFamilies(products: ProductTile[]): ProductTile[] {
  const seen = new Set<string>()
  return products.filter((product) => {
    if (!product.is_full_set) return true
    const family = setListingFamily(product)
    if (seen.has(family)) return false
    seen.add(family)
    return true
  })
}

export const isCrystalPiece = (product: ProductTile) =>
  /crystal/i.test(product.product_type) || /crystal/i.test(product.slug)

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
  const configured = configurationColors(product, sets)
  if (configured) return stableColorOrder(configured)
  const own: SetColor[] = product.finishes.map((finish) => ({
    slug: product.slug,
    finish,
    current: true,
  }))
  const family = setListingFamily(product)
  const members =
    (family
      ? [
          ...new Set([
            product.collection.slug,
            ...sets
              .filter((s) => setListingFamily(s) === family)
              .map((s) => s.collection.slug),
          ]),
        ]
      : COLOR_FAMILIES[colorFamilyOf(product.collection.slug)])
  if (!members) return stableColorOrder(own)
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
  return stableColorOrder(colors)
}

/** setColors for one set, loading the list of sets when a card needs it. */
export function useSetColors(product: ProductTile): SetColor[] {
  const { data } = useAllSets()
  return setColors(product, data?.results ?? [])
}
