import { useState } from 'react'
import { useProduct } from './queries'
import { setColors, useAllSets, type SetColor } from './setColors'
import { setImage } from './shop'
import type { ProductTile } from './types'

/** A swatch previews its real catalogue variant without leaving the card. */
export function useSetCardSelection(product: ProductTile, catalogImageFirst = false) {
  const { data } = useAllSets()
  const sets = data?.results ?? []
  const [selection, select] = useState<(SetColor & { owner: string }) | null>(null)
  const chosen = selection?.owner === product.slug ? selection : null
  const query = useProduct(chosen?.slug)
  const detail = query.data?.slug === chosen?.slug ? query.data : undefined
  const active = detail ?? sets.find(p => p.slug === chosen?.slug) ?? product
  const finish = chosen?.finish.slug ?? product.default_finish ?? product.finishes[0]?.slug
  const source = chosen && detail?.images_by_finish[finish ?? '']?.[0]
    || (catalogImageFirst ? active.image ?? active.card_image ?? null : setImage(active))
  return {
    active, source, finish,
    colors: setColors(product, sets),
    select: (color: SetColor) => select({ ...color, owner: product.slug }),
    selected: (color: SetColor) => color.slug === active.slug && color.finish.slug === finish,
    to: `/products/${active.slug}${finish ? `?finish=${encodeURIComponent(finish)}` : ''}`,
  }
}
