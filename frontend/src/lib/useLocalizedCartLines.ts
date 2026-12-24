import { useQueries, useQuery } from '@tanstack/react-query'
import type { CartLine } from '@/stores/cart'
import { apiGet } from './api'
import type { CrystalProduct } from './crystal'
import type { Finish, ProductDetail } from './types'
import { useLang } from './useLang'
import { localizeCartLine } from './cartLabels'

/** Recover translated labels even for carts saved before language switching was supported. */
export function useLocalizedCartLines(lines: CartLine[], enabled = true) {
  const lang = useLang()
  const slugs = [...new Set(lines.filter(l => l.kind !== 'crystal').map(l => l.slug))]
  const products = useQueries({ queries: slugs.map(slug => ({
    queryKey: ['product', slug, lang],
    queryFn: () => apiGet<ProductDetail>(`products/${slug}/`, lang),
    enabled,
    staleTime: 30_000,
  })) })
  const crystals = useQuery({
    queryKey: ['crystal', lang],
    queryFn: () => apiGet<CrystalProduct[]>('crystal/', lang),
    enabled: enabled && lines.some(l => l.kind === 'crystal'),
    staleTime: 30_000,
  })
  const finishes = useQuery({
    queryKey: ['finishes', lang],
    queryFn: () => apiGet<Finish[]>('finishes/', lang),
    enabled: enabled && lines.some(l => l.finish),
    staleTime: 60 * 60 * 1000,
  })
  return lines.map(line => localizeCartLine(line, lang,
    products[slugs.indexOf(line.slug)]?.data,
    crystals.data?.find(c => c.slug === line.slug), finishes.data))
}
